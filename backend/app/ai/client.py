"""OpenAI-compatible chat client with a provider fallback chain.

OpenRouter is primary, DeepSeek and a custom endpoint are fallbacks. Every call returns
the model that actually answered, so a degraded free model is visible in the data
rather than guessed at.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

import httpx

from app.core.config import settings
from app.core.logging import get_logger

log = get_logger(__name__)


class AIUnavailable(Exception):
    """No provider answered. Callers degrade, they never crash."""


@dataclass(frozen=True)
class AIResult:
    content: str
    model: str
    provider: str
    tokens_in: int | None = None
    tokens_out: int | None = None
    latency_ms: int | None = None


def _providers() -> list[tuple[str, str, str]]:
    """(name, base_url, api_key) in priority order, skipping unconfigured ones."""
    chain: list[tuple[str, str, str]] = []
    if settings.openrouter_api_key:
        chain.append(("openrouter", settings.openrouter_base_url, settings.openrouter_api_key))
    if settings.deepseek_api_key:
        chain.append(("deepseek", settings.deepseek_base_url, settings.deepseek_api_key))
    if settings.custom_ai_base_url and settings.custom_ai_api_key:
        chain.append(("custom", settings.custom_ai_base_url, settings.custom_ai_api_key))

    order = [name.strip() for name in settings.ai_provider_order.split(",") if name.strip()]
    if order:
        rank = {name: index for index, name in enumerate(order)}
        chain.sort(key=lambda entry: rank.get(entry[0], len(rank)))
    return chain


# prefixes people put on model ids to say which provider serves them
MODEL_PREFIXES = ("openrouter/", "opencode-go/", "opencode/", "custom/", "deepseek/")


def model_for(provider: str, model: str) -> str:
    """Returns the bare model id the endpoint expects.

    A stored id may carry a provider prefix. The chain can be reordered, so the prefix is
    stripped for any known provider, not only the one being called.
    """
    for prefix in (f"{provider}/", *MODEL_PREFIXES):
        if model.startswith(prefix):
            model = model[len(prefix) :]
            break

    # OpenRouter wants vendor/model. A bare id from another provider is best guessed
    # from its first token ("deepseek-v4.1-flash" -> "deepseek/deepseek-v4.1-flash").
    if provider == "openrouter" and "/" not in model:
        vendor = model.split("-")[0]
        if vendor:
            return f"{vendor}/{model}"
    return model


async def complete(
    *,
    prompt: str,
    model: str,
    system: str | None = None,
    json_mode: bool = False,
    temperature: float = 0.2,
    timeout: int | None = None,
) -> AIResult:
    """Tries each provider in order. Raises AIUnavailable only when all fail."""
    providers = _providers()
    if not providers:
        raise AIUnavailable("No AI provider is configured")

    # A free tier answering 429 is normal, not exceptional: try the configured
    # alternatives before declaring the whole AI layer unavailable.
    attempts: list[str] = [model]
    for candidate in (m.strip() for m in settings.ai_model_fallbacks.split(",")):
        if candidate and candidate not in attempts:
            attempts.append(candidate)

    messages: list[dict[str, str]] = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})

    errors: list[str] = []
    for attempt_model in attempts:
      for name, base_url, api_key in providers:
        body: dict[str, Any] = {
            "model": model_for(name, attempt_model),
            "messages": messages,
            "temperature": temperature,
        }
        if json_mode:
            body["response_format"] = {"type": "json_object"}

        try:
            async with httpx.AsyncClient(timeout=timeout or settings.ai_request_timeout_seconds) as client:
                response = await client.post(
                    f"{base_url.rstrip('/')}/chat/completions",
                    json=body,
                    headers={
                        "Authorization": f"Bearer {api_key}",
                        "Content-Type": "application/json",
                        "HTTP-Referer": settings.app_base_url,
                        "X-Title": settings.app_name,
                        **(
                            {"x-opencode-session": settings.ai_session_id}
                            if name == "custom"
                            else {}
                        ),
                    },
                )
        except httpx.HTTPError as exc:
            errors.append(f"{name}/{attempt_model}: {exc}")
            continue

        if response.status_code >= 400:
            errors.append(f"{name}/{attempt_model}: HTTP {response.status_code}")
            log.warning(
                "ai.provider_failed",
                provider=name,
                model=attempt_model,
                status=response.status_code,
            )
            continue

        payload = response.json()
        try:
            content = payload["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError):
            errors.append(f"{name}: malformed response")
            continue

        usage = payload.get("usage") or {}
        return AIResult(
            content=content,
            model=payload.get("model", body["model"]),
            provider=name,
            tokens_in=usage.get("prompt_tokens"),
            tokens_out=usage.get("completion_tokens"),
        )

    log.error("ai.all_providers_failed", errors=errors)
    raise AIUnavailable("; ".join(errors)[:400])


def parse_json(raw: str) -> dict:
    """Models sometimes wrap JSON in prose or fences. Recover instead of failing."""
    text = raw.strip()
    if text.startswith("```"):
        text = text.split("```")[1] if "```" in text[3:] else text[3:]
        text = text.removeprefix("json").strip()
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        start, end = text.find("{"), text.rfind("}")
        if start == -1 or end <= start:
            return {}
        try:
            parsed = json.loads(text[start : end + 1])
        except json.JSONDecodeError:
            return {}
    return parsed if isinstance(parsed, dict) else {}
