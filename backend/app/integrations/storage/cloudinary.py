"""Cloudinary uploads over the plain REST API.

No SDK: the signed upload is a handful of parameters and a SHA-1, and avoiding the
dependency keeps the deploy image small. Only the returned public id and secure URL
are stored; transformation happens at render time.
"""

from __future__ import annotations

import hashlib
import time
from dataclasses import dataclass

import httpx

from app.core.config import settings
from app.core.logging import get_logger

log = get_logger(__name__)


class StorageError(Exception):
    pass


@dataclass(frozen=True)
class StoredAsset:
    public_id: str
    url: str
    width: int | None = None
    height: int | None = None


def is_configured() -> bool:
    return bool(
        settings.cloudinary_cloud_name
        and settings.cloudinary_api_key
        and settings.cloudinary_api_secret
    )


def _signature(params: dict[str, str]) -> str:
    """Cloudinary signs the alphabetically sorted, &-joined params plus the secret."""
    to_sign = "&".join(f"{key}={params[key]}" for key in sorted(params))
    return hashlib.sha1(f"{to_sign}{settings.cloudinary_api_secret}".encode()).hexdigest()


async def upload_bytes(
    data: bytes,
    *,
    filename: str,
    content_type: str,
    folder: str | None = None,
) -> StoredAsset:
    """Direct upload for files the owner attaches (notes, reference images)."""
    if not is_configured():
        raise StorageError("Cloudinary is not configured")
    if len(data) > settings.storage_max_upload_mb * 1024 * 1024:
        raise StorageError(f"File larger than {settings.storage_max_upload_mb} MB")

    params = {
        "folder": folder or settings.cloudinary_folder,
        "timestamp": str(int(time.time())),
    }
    params["signature"] = _signature(params)
    endpoint = f"https://api.cloudinary.com/v1_1/{settings.cloudinary_cloud_name}/auto/upload"

    try:
        async with httpx.AsyncClient(timeout=60) as client:
            response = await client.post(
                endpoint,
                data={**params, "api_key": settings.cloudinary_api_key},
                files={"file": (filename, data, content_type)},
            )
    except httpx.HTTPError as exc:
        raise StorageError(f"upload failed: {exc}") from exc

    if response.status_code >= 400:
        raise StorageError(f"cloudinary {response.status_code}: {response.text[:200]}")

    payload = response.json()
    return StoredAsset(
        public_id=payload["public_id"],
        url=payload.get("secure_url") or payload.get("url", ""),
        width=payload.get("width"),
        height=payload.get("height"),
    )


async def upload_from_url(source_url: str, *, folder: str | None = None) -> StoredAsset:
    """Remote fetch-and-store. Cloudinary pulls the file, so we never proxy bytes."""
    if not is_configured():
        raise StorageError("Cloudinary is not configured")

    target_folder = folder or settings.cloudinary_folder
    params = {
        "file": source_url,
        "folder": target_folder,
        "timestamp": str(int(time.time())),
    }
    params["signature"] = _signature({k: v for k, v in params.items() if k != "file"})
    params["api_key"] = settings.cloudinary_api_key

    endpoint = (
        f"https://api.cloudinary.com/v1_1/{settings.cloudinary_cloud_name}/image/upload"
    )
    try:
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(endpoint, data=params)
    except httpx.HTTPError as exc:
        raise StorageError(f"upload failed: {exc}") from exc

    if response.status_code >= 400:
        raise StorageError(f"cloudinary {response.status_code}: {response.text[:200]}")

    payload = response.json()
    return StoredAsset(
        public_id=payload["public_id"],
        url=payload.get("secure_url") or payload.get("url", ""),
        width=payload.get("width"),
        height=payload.get("height"),
    )


def transformed_url(public_id: str, width: int = 600) -> str:
    """Card-sized URL. Cheap because Cloudinary transforms on delivery."""
    return (
        f"https://res.cloudinary.com/{settings.cloudinary_cloud_name}/image/upload/"
        f"w_{width},q_auto,f_auto/{public_id}"
    )


async def delete_asset(public_id: str) -> bool:
    """Idempotent delete. A missing asset is not an error worth raising."""
    if not is_configured() or not public_id:
        return False

    params = {"public_id": public_id, "timestamp": str(int(time.time()))}
    params["signature"] = _signature(params)
    params["api_key"] = settings.cloudinary_api_key
    endpoint = (
        f"https://api.cloudinary.com/v1_1/{settings.cloudinary_cloud_name}/image/destroy"
    )
    try:
        async with httpx.AsyncClient(timeout=20) as client:
            response = await client.post(endpoint, data=params)
    except httpx.HTTPError as exc:
        log.warning("storage.delete_failed", public_id=public_id, error=str(exc))
        return False
    return response.status_code < 400
