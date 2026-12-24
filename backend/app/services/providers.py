import io
import tempfile
import time
import wave
from pathlib import Path

import httpx
from fastapi import HTTPException

from app.core.config import settings

_THREATS = ("MALWARE", "SOCIAL_ENGINEERING")
# One cooldown per provider per worker. Never cache submitted URLs or API keys.
_cooldowns: dict[str, float] = {}


def _listed(data, web_risk):
    if data == {}:
        return False
    if not isinstance(data, dict) or "error" in data:
        raise ValueError("Invalid provider response")
    if web_risk:
        threat = data.get("threat")
        if not isinstance(threat, dict):
            raise ValueError("Missing threat")
        types = threat.get("threatTypes")
        if not isinstance(types, list) or not types or not all(t in _THREATS for t in types):
            raise ValueError("Invalid threat types")
        return True
    matches = data.get("matches")
    if not isinstance(matches, list) or not all(
        isinstance(match, dict) and match.get("threatType") in _THREATS for match in matches
    ):
        raise ValueError("Invalid threat matches")
    return bool(matches)


def reputation(url):
    cfg = settings()
    provider = cfg.reputation_provider
    if provider == "disabled" or not cfg.reputation_api_key:
        return {"status": "unconfigured", "listed": None}
    if _cooldowns.get(provider, 0) > time.monotonic():
        return {"status": "rate_limited", "listed": None}
    web_risk = provider == "google-web-risk"
    options = {
        "headers": {"X-Goog-Api-Key": cfg.reputation_api_key},
        "timeout": 5,
        "follow_redirects": False,
        "trust_env": False,
    }
    try:
        # Fixed Google endpoints. The submitted destination is data only.
        if web_risk:
            response = httpx.get(
                "https://webrisk.googleapis.com/v1/uris:search",
                params={"threatTypes": list(_THREATS), "uri": url},
                **options,
            )
        else:
            response = httpx.post(
                "https://safebrowsing.googleapis.com/v4/threatMatches:find",
                json={
                    "client": {"clientId": "scan-shield", "clientVersion": "0.1"},
                    "threatInfo": {
                        "threatTypes": list(_THREATS),
                        "platformTypes": ["ANY_PLATFORM"],
                        "threatEntryTypes": ["URL"],
                        "threatEntries": [{"url": url}],
                    },
                },
                **options,
            )
        if response.status_code == 429:
            retry = response.headers.get("retry-after", "")
            seconds = int(retry) if len(retry) <= 8 and retry.isdecimal() else 60
            _cooldowns[provider] = time.monotonic() + min(max(seconds, 1), 3600)
            return {"status": "rate_limited", "listed": None}
        response.raise_for_status()
        return {"status": "available", "listed": _listed(response.json(), web_risk)}
    except (httpx.HTTPError, ValueError):
        return {"status": "unavailable", "listed": None}


def validate_audio(data):
    cfg = settings()
    if not data or len(data) > cfg.max_audio_bytes:
        raise HTTPException(413, "WAV must be non-empty and at most 10 MB")
    try:
        with wave.open(io.BytesIO(data)) as recording:
            duration = recording.getnframes() / recording.getframerate()
            if (
                recording.getnchannels() not in {1, 2}
                or recording.getsampwidth() not in {1, 2, 3, 4}
                or not 8000 <= recording.getframerate() <= 48000
                or not 0 < duration <= cfg.max_audio_seconds
            ):
                raise ValueError("Unsupported WAV parameters")
            expected = recording.getnframes() * recording.getnchannels() * recording.getsampwidth()
            if len(recording.readframes(recording.getnframes())) != expected:
                raise ValueError("Truncated audio")
        return duration
    except (wave.Error, EOFError, ValueError, ZeroDivisionError) as exc:
        raise HTTPException(422, "Valid PCM WAV, 8-48 kHz, max 180 seconds required") from exc


def transcribe(data):
    validate_audio(data)
    cfg = settings()
    if not cfg.speech_model_path:
        raise HTTPException(
            503, "Speech recognition is not configured. Submit a transcript instead."
        )
    if not Path(cfg.speech_model_path).is_dir():
        raise HTTPException(503, "Local speech model unavailable")
    try:
        from faster_whisper import WhisperModel

        # TemporaryDirectory deletes uploaded audio on success and failure.
        with tempfile.TemporaryDirectory(prefix="scan-shield-") as folder:
            path = Path(folder) / "audio.wav"
            path.write_bytes(data)
            model = WhisperModel(
                cfg.speech_model_path,
                device="cpu",
                compute_type="int8",
                local_files_only=True,
                cpu_threads=2,
            )
            segments, _ = model.transcribe(str(path), beam_size=1, language="en")
            transcript = " ".join(segment.text.strip() for segment in segments)
            if not transcript.strip() or len(transcript) > 20000:
                raise HTTPException(422, "No usable speech transcript")
            return transcript
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(503, "Speech recognition unavailable; retry or submit text") from exc
