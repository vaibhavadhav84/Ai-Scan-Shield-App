"""Offline provider contracts. No external messages, requests or model downloads."""

import io
import sys
import wave
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, call

import httpx
import pytest
from fastapi import HTTPException

from app.core.config import Settings
from app.services import mail, providers


@pytest.mark.parametrize("tls_failure", [False, True])
def test_smtp_requires_tls_before_login_and_delivery(monkeypatch, tls_failure):
    cfg = Settings(
        smtp_host="smtp.invalid",
        smtp_user="sender",
        smtp_password="fixture",
        mail_from="sender@example.com",
    )
    monkeypatch.setattr(mail, "settings", lambda: cfg)
    smtp = MagicMock()
    monkeypatch.setattr(mail.smtplib, "SMTP", smtp)
    client = smtp.return_value.__enter__.return_value
    if tls_failure:
        client.starttls.side_effect = OSError("unavailable")
        with pytest.raises(HTTPException) as error:
            mail.send_action("user@example.com", "verification", "test-token")
        assert error.value.status_code == 503
        client.login.assert_not_called()
        client.send_message.assert_not_called()
        return
    assert mail.send_action("user@example.com", "verification", "test-token") == {
        "delivery": "email"
    }
    assert [item[0] for item in client.method_calls] == ["starttls", "login", "send_message"]
    assert client.starttls.call_args.kwargs["context"].check_hostname
    assert client.login.call_args == call("sender", "fixture")
    message = client.send_message.call_args.args[0]
    assert message["To"] == "user@example.com"
    assert "test-token" in message.get_content()


@pytest.mark.parametrize(
    "response,listed",
    [
        ({}, False),
        ({"matches": [{"threatType": "MALWARE"}]}, True),
        ([], None),
        ({"matches": "invalid"}, None),
    ],
)
def test_reputation_fixed_endpoint_and_response(monkeypatch, response, listed):
    cfg = Settings(
        reputation_provider="google-safe-browsing",
        reputation_api_key="fixture",
        reputation_noncommercial_use=True,
    )
    monkeypatch.setattr(providers, "settings", lambda: cfg)

    def post(url, **kwargs):
        assert url == "https://safebrowsing.googleapis.com/v4/threatMatches:find"
        assert kwargs["json"]["threatInfo"]["threatEntries"] == [
            {"url": "https://example.invalid/"}
        ]
        return httpx.Response(200, json=response, request=httpx.Request("POST", url))

    monkeypatch.setattr(providers.httpx, "post", post)
    result = providers.reputation("https://example.invalid/")
    assert result["listed"] is listed
    assert result["status"] == ("unavailable" if listed is None else "available")


@pytest.mark.parametrize("fail", [True, False])
def test_speech_local_only_and_temporary_file_cleanup(monkeypatch, tmp_path, fail):
    cfg = Settings(speech_model_path=str(tmp_path))
    monkeypatch.setattr(providers, "settings", lambda: cfg)
    audio = io.BytesIO()
    with wave.open(audio, "wb") as wav:
        wav.setparams((1, 2, 8000, 0, "NONE", "not compressed"))
        wav.writeframes(bytes(16000))
    paths = []

    def transcribe(path, **kwargs):
        paths.append(Path(path))
        assert paths[0].read_bytes() == audio.getvalue()
        if fail:
            raise RuntimeError("fixture failure")
        return [SimpleNamespace(text="fixture transcript")], None

    model = MagicMock(return_value=SimpleNamespace(transcribe=transcribe))
    monkeypatch.setitem(sys.modules, "faster_whisper", SimpleNamespace(WhisperModel=model))
    if fail:
        with pytest.raises(HTTPException) as error:
            providers.transcribe(audio.getvalue())
        assert error.value.status_code == 503
    else:
        assert providers.transcribe(audio.getvalue()) == "fixture transcript"
    assert model.call_args.kwargs["local_files_only"] is True
    assert not paths[0].parent.exists()
