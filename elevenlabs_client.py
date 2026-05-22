"""ElevenLabs text-to-speech helpers for the CUH R&D assistant."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from urllib import error, parse, request


ELEVENLABS_LOGO_WHITE = (
    "https://11labs-nonprd-15f22c1d.s3.eu-west-3.amazonaws.com/"
    "0b9cd3e1-9fad-4a5b-b3a0-c96b0a1f1d2b/elevenlabs-logo-white.png"
)


@dataclass(frozen=True)
class ElevenLabsSettings:
    api_key: str
    voice_id: str
    model_id: str
    output_format: str
    stability: float
    similarity_boost: float
    style: float
    use_speaker_boost: bool


def synthesize_speech(text: str, settings: ElevenLabsSettings) -> bytes:
    if not settings.api_key.strip():
        raise ValueError("Add an ElevenLabs API key in the sidebar first.")
    if not settings.voice_id.strip():
        raise ValueError("Add an ElevenLabs voice ID in the sidebar first.")

    query = parse.urlencode({"output_format": settings.output_format})
    endpoint = (
        f"https://api.elevenlabs.io/v1/text-to-speech/"
        f"{parse.quote(settings.voice_id.strip())}?{query}"
    )
    payload = {
        "text": text,
        "model_id": settings.model_id.strip() or "eleven_multilingual_v2",
        "voice_settings": {
            "stability": settings.stability,
            "similarity_boost": settings.similarity_boost,
            "style": settings.style,
            "use_speaker_boost": settings.use_speaker_boost,
        },
    }
    headers = {
        "Accept": "audio/mpeg",
        "Content-Type": "application/json",
        "xi-api-key": settings.api_key.strip(),
    }
    http_request = request.Request(
        endpoint,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    try:
        with request.urlopen(http_request, timeout=45) as response:
            return response.read()
    except error.HTTPError as exc:
        details = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"ElevenLabs request failed with HTTP {exc.code}: {details[:500]}") from exc
    except error.URLError as exc:
        raise RuntimeError(f"ElevenLabs request failed: {exc.reason}") from exc


def prepare_narration_text(text: str, *, max_chars: int = 4500) -> str:
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"[*_`>#]", "", text)
    text = re.sub(r"\n\s*-\s*", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) > max_chars:
        return text[: max_chars - 40].rstrip() + " Text shortened for narration."
    return text
