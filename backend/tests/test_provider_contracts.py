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
        mail_from_name="Scan Shield Team",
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
    assert message["From"] == "Scan Shield Team <sender@example.com>"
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


@pytest.mark.parametrize(
    "body,listed",
    [
        ({}, False),
        ({"threat": {"threatTypes": ["SOCIAL_ENGINEERING"]}}, True),
        ({"threat": {}}, None),
        ({"threat": {"threatTypes": ["UNKNOWN"]}}, None),
        ({"error": {"code": 403}}, None),
    ],
)
def test_web_risk_request_and_response(monkeypatch, body, listed):
    cfg = Settings(reputation_provider="google-web-risk", reputation_api_key="fixture")
    monkeypatch.setattr(providers, "settings", lambda: cfg)

    def get(endpoint, **options):
        assert endpoint == "https://webrisk.googleapis.com/v1/uris:search"
        assert options["headers"] == {"X-Goog-Api-Key": "fixture"}
        assert options["params"] == {
            "uri": "https://example.invalid/path?q=1",
            "threatTypes": ["MALWARE", "SOCIAL_ENGINEERING"],
        }
        assert not options["follow_redirects"] and not options["trust_env"]
        return httpx.Response(200, json=body, request=httpx.Request("GET", endpoint))

    monkeypatch.setattr(providers.httpx, "get", get)
    result = providers.reputation("https://example.invalid/path?q=1")
    assert result["listed"] is listed
    assert result["status"] == ("unavailable" if listed is None else "available")


def test_web_risk_quota_cooldown_and_consent(client, headers, monkeypatch):
    cfg = Settings(reputation_provider="google-web-risk", reputation_api_key="fixture")
    monkeypatch.setattr(providers, "settings", lambda: cfg)
    monkeypatch.setattr(providers, "_cooldowns", {})
    clock = SimpleNamespace(monotonic=lambda: 10)
    monkeypatch.setattr(providers, "time", clock)
    request = httpx.Request("GET", "https://webrisk.googleapis.com/v1/uris:search")
    get = MagicMock(
        side_effect=[
            httpx.Response(429, headers={"Retry-After": "30"}, request=request),
            httpx.Response(200, json={"threat": {"threatTypes": ["MALWARE"]}}, request=request),
        ]
    )
    monkeypatch.setattr(providers.httpx, "get", get)

    def scan(consent=True):
        return client.post(
            "/api/v1/scans",
            headers=headers,
            json={
                "channel": "url",
                "content": "https://example.com/",
                "allow_external_reputation": consent,
            },
        ).json()

    assert scan(False)["reputation"]["status"] == "not_consented"
    get.assert_not_called()
    for _ in range(2):
        result = scan()
        assert result["reputation"] == {"status": "rate_limited", "listed": None}
        assert "lexical" in str(result["limitations"])
    assert get.call_count == 1
    clock.monotonic = lambda: 41
    assert scan()["risk_level"] == "High Risk"
    assert get.call_count == 2


def test_smtp_implicit_tls(monkeypatch):
    cfg = Settings(smtp_host="smtp.invalid", smtp_port=465, mail_from="test@example.com")
    monkeypatch.setattr(mail, "settings", lambda: cfg)
    smtp = MagicMock()
    monkeypatch.setattr(mail.smtplib, "SMTP_SSL", smtp)
    mail.send_action("user@example.com", "reset", "fixture")
    assert smtp.call_args.kwargs["context"].check_hostname
    client = smtp.return_value.__enter__.return_value
    client.starttls.assert_not_called()
    client.send_message.assert_called_once()


@pytest.mark.parametrize("purpose", ["verification", "password"])
def test_failed_delivery_private_response(client, headers, monkeypatch, purpose, caplog):
    from app.core.config import settings

    cfg = settings()
    monkeypatch.setattr(cfg, "smtp_host", "smtp.invalid")
    monkeypatch.setattr(cfg, "mail_from", "test@example.com")
    smtp = MagicMock(side_effect=OSError("private diagnostic"))
    monkeypatch.setattr(mail.smtplib, "SMTP", smtp)
    route = f"/api/v1/auth/{purpose}/request"
    known = client.post(route, json={"email": "tester@example.com"})
    unknown = client.post(route, json={"email": "other@example.com"})
    smtp.assert_called_once()
    assert known.status_code == unknown.status_code == 200
    assert known.json() == unknown.json()
    assert "private diagnostic" not in caplog.text
    assert "tester@example.com" not in caplog.text


@pytest.mark.parametrize(
    "host", ["intranet", "router.lan", "127.1", "0x7f.0.0.1", "printer.home.arpa"]
)
def test_private_forms_do_not_leave_backend(monkeypatch, host):
    from app.schemas import ScanInput
    from app.services.detection import detect

    monkeypatch.setattr(
        "app.services.detection.reputation", lambda _: pytest.fail("private lookup")
    )
    result = detect(
        ScanInput(channel="url", content=f"https://{host}/", allow_external_reputation=True)
    )
    assert result["reputation"]["status"] == "internal_destination_skipped"


def test_provider_configuration_redacts_secrets():
    cfg = Settings(smtp_password="fake-smtp-secret", reputation_api_key="fake-api-secret")
    assert "fake-" not in repr(cfg)
    with pytest.raises(ValueError, match="SMTP_USER"):
        Settings(smtp_host="smtp.invalid", mail_from="test@example.com", smtp_user="sender")
    with pytest.raises(ValueError, match="API key"):
        Settings(environment="production", reputation_provider="google-web-risk")


def test_web_risk_never_follows_redirects_or_logs_urls(monkeypatch, caplog):
    cfg = Settings(reputation_provider="google-web-risk", reputation_api_key="fixture-key")
    monkeypatch.setattr(providers, "settings", lambda: cfg)
    seen = []

    def get(endpoint, **kwargs):
        seen.append(endpoint)
        assert kwargs["follow_redirects"] is False
        return httpx.Response(
            302,
            headers={"location": "https://example.invalid"},
            request=httpx.Request("GET", endpoint, params=kwargs["params"]),
        )

    monkeypatch.setattr(providers.httpx, "get", get)
    result = providers.reputation("https://example.invalid/?private-marker")
    assert result == {"status": "unavailable", "listed": None}
    assert seen == ["https://webrisk.googleapis.com/v1/uris:search"]
    assert "private-marker" not in caplog.text and "fixture-key" not in caplog.text
