"""Vercel entrypoint.

Vercel runs this file as the serverless function for every /api/v1/* request. The
FastAPI app itself is unchanged; only the import path needs help, because the code
lives in backend/.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.main import app  # noqa: E402  (import after the path is set)

# Vercel's Python runtime accepts an ASGI callable named `app`
__all__ = ["app"]
