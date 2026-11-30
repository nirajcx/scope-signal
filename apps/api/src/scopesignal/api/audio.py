"""Speech-to-text transcription endpoint backed by Groq Whisper."""

from __future__ import annotations

import base64
import binascii
import os

import httpx
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from .dependencies import CurrentUser

router = APIRouter(prefix="/api/audio", tags=["audio"])
DEFAULT_TRANSCRIBE_URL = "https://api.groq.com/openai/v1/audio/transcriptions"
DEFAULT_WHISPER_MODEL = "whisper-large-v3-turbo"
DEFAULT_MAX_AUDIO_BYTES = 10 * 1024 * 1024
DEFAULT_TRANSCRIBE_TIMEOUT = 45.0


class TranscribeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    audio_base64: str = Field(min_length=1)
    filename: str = Field(default="voice.webm", min_length=1, max_length=120)
    language: str | None = Field(default=None, max_length=16)


class TranscribeResponse(BaseModel):
    text: str


@router.post("/transcribe", response_model=TranscribeResponse)
def transcribe_audio(
    payload: TranscribeRequest, user: CurrentUser
) -> TranscribeResponse:
    _ = user
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key:
        raise HTTPException(503, detail="GROQ_API_KEY is not configured")
    try:
        audio_bytes = base64.b64decode(payload.audio_base64, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise HTTPException(422, detail="Invalid audio payload") from exc
    max_audio_bytes = int(os.getenv("MAX_AUDIO_BYTES", str(DEFAULT_MAX_AUDIO_BYTES)))
    if not audio_bytes or len(audio_bytes) > max_audio_bytes:
        raise HTTPException(413, detail="Audio exceeds configured size limit")

    transcribe_url = os.getenv("GROQ_TRANSCRIBE_URL", DEFAULT_TRANSCRIBE_URL).strip()
    model = os.getenv("GROQ_WHISPER_MODEL", DEFAULT_WHISPER_MODEL).strip()
    timeout = float(
        os.getenv("GROQ_TRANSCRIBE_TIMEOUT_SECONDS", str(DEFAULT_TRANSCRIBE_TIMEOUT))
    )
    data: dict[str, str] = {"model": model}
    if payload.language:
        data["language"] = payload.language

    try:
        with httpx.Client(timeout=timeout) as client:
            resp = client.post(
                transcribe_url,
                headers={"Authorization": f"Bearer {api_key}"},
                data=data,
                files={"file": (payload.filename, audio_bytes, "audio/webm")},
            )
            resp.raise_for_status()
            body = resp.json()
    except (httpx.HTTPError, ValueError) as exc:
        raise HTTPException(502, detail="Speech transcription failed") from exc

    return TranscribeResponse(text=str(body.get("text", "")).strip())
