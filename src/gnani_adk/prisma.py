"""Prisma REST and options shared with the realtime handshake."""

import json
import os
from typing import Any, Literal, TypedDict

import httpx

PrismaModel = Literal["prisma-v2.5", "prisma-v3.0"]


class PrismaOptions(TypedDict, total=False):
    format: Literal["verbatim", "transcribe", "codemix", "transliterate"]
    keyterms: list[str]
    speaker_names: list[str]
    previous_text: str
    topic: str
    bias_list: list[str]
    bias_score: float
    substitution_map: list[dict[str, object]]
    enable_substitution: bool
    itn_native_numerals: bool


def resolve_api_key(value: str | None) -> str:
    key = value or os.getenv("GNANI_API_KEY")
    if not key:
        raise ValueError("Set GNANI_API_KEY or pass api_key")
    return key


def fields(
    model: PrismaModel, language_code: str, options: PrismaOptions | None
) -> dict[str, str]:
    values = options or {}
    if model not in ("prisma-v2.5", "prisma-v3.0"):
        raise ValueError("Unknown Prisma model")
    if model == "prisma-v2.5" and (
        language_code == "indic-auto"
        or values.get("format") in ("codemix", "transliterate")
        or set(values) & {"keyterms", "speaker_names", "previous_text", "topic"}
    ):
        raise ValueError("These recognition options require Prisma v3.0")
    if model == "prisma-v3.0" and set(values) & {"bias_score", "bias_list"}:
        raise ValueError("Use keyterms with Prisma v3.0")
    if set(values) - PrismaOptions.__annotations__.keys():
        raise ValueError("Unknown Prisma option")
    return {
        "model": model,
        "language_code": language_code,
        **{
            k: v if isinstance(v, str) else json.dumps(v, ensure_ascii=True)
            for k, v in values.items()
        },
    }


async def transcribe(
    audio: bytes,
    *,
    filename: str = "audio.wav",
    model: PrismaModel = "prisma-v3.0",
    language_code: str = "en-IN",
    options: PrismaOptions | None = None,
    api_key: str | None = None,
    base_url: str = "https://api.vachana.ai",
    request_timeout: float = 60,
) -> dict[str, Any]:
    """Transcribe up to 30 seconds and return the full provider response."""
    async with httpx.AsyncClient(base_url=base_url, timeout=request_timeout) as client:
        response = await client.post(
            "/stt/v3",
            headers={"X-API-Key-ID": resolve_api_key(api_key)},
            data=fields(model, language_code, options),
            files={"audio_file": (filename, audio)},
        )
        response.raise_for_status()
        return response.json()
