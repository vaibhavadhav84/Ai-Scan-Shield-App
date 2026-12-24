"""Explicit provider checks. Default mode reads configuration without network access."""

import argparse
import getpass
import logging
import os
import secrets
import sys
import tempfile
from pathlib import Path

from dotenv import dotenv_values
from pydantic import EmailStr, TypeAdapter

from app.core.config import settings


def check_reputation():
    from app.services.providers import reputation

    # Google test fixture, sent only as data to the configured reputation service.
    result = reputation("http://testsafebrowsing.appspot.com/s/malware.html")
    if result["listed"] is not True:
        raise SystemExit(f"Expected test threat match missing ({result['status']}).")
    print("Reputation test threat matched.")


def check_mail(recipient):
    from alembic import command
    from alembic.config import Config
    from fastapi.testclient import TestClient

    # This command runs in a fresh process. Configure SQLite before importing the engine.
    if "app.core.database" in sys.modules:
        raise SystemExit("Run the mail check in a new process from backend/.")
    with tempfile.TemporaryDirectory(prefix="shield-mail-") as temp:
        os.environ.update(
            ENVIRONMENT="test",
            DATABASE_URL=f"sqlite:///{Path(temp).as_posix()}/mail.db",
            MODEL_PATH="",
            SPEECH_MODEL_PATH="",
        )
        settings.cache_clear()
        command.upgrade(Config("alembic.ini"), "head")
        from app.core.database import engine
        from app.main import app

        try:
            with TestClient(app, base_url="https://localhost/api/v1/auth/") as client:
                verify_inbox(client, recipient)
        finally:
            engine.dispose()


def verify_inbox(client, recipient):
    def post(path, data, expected=200):
        response = client.post(path, json=data)
        if response.status_code != expected:
            raise SystemExit(f"Mail check failed at {path} (HTTP {response.status_code}).")
        return response.json()

    account = {"email": recipient, "password": secrets.token_urlsafe(24)}
    registration = post("register", account, 201)
    if registration.get("delivery") != "email":
        raise SystemExit("SMTP did not accept the verification message.")
    verify = {"token": getpass.getpass("Verification code from the test inbox: ").strip()}
    post("verification/confirm", verify)
    post("verification/confirm", verify, 400)
    post("password/request", {"email": recipient})
    account["password"] = secrets.token_urlsafe(24)
    reset = {
        "token": getpass.getpass("Reset code from the test inbox: ").strip(),
        "password": account["password"],
    }
    post("password/confirm", reset)
    post("password/confirm", reset, 400)
    post("login", account)
    print("Inbox verification, reset, replay rejection and new-password login passed.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--lookup", action="store_true", help="Send Google test URI for lookup")
    group.add_argument(
        "--send-test-mail", action="store_true", help="Send two messages to PHASE2_TEST_RECIPIENT"
    )
    args = parser.parse_args()
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    cfg = settings()
    mail_ready = bool(cfg.smtp_host and cfg.mail_from)
    lookup_ready = cfg.reputation_provider != "disabled" and bool(cfg.reputation_api_key)
    print("SMTP configured:", mail_ready)
    print("Reputation provider:", cfg.reputation_provider, "configured:", lookup_ready)
    if args.lookup:
        if not lookup_ready:
            raise SystemExit("Configure a reputation provider and API key first.")
        check_reputation()
    elif args.send_test_mail:
        if not mail_ready or not sys.stdin.isatty():
            raise SystemExit("Configured SMTP and an interactive terminal are required.")
        key = "PHASE2_TEST_RECIPIENT"
        recipient = TypeAdapter(EmailStr).validate_python(
            os.environ.get(key) or dotenv_values(".env").get(key)
        )
        check_mail(str(recipient))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        raise SystemExit("Provider check failed. Check configuration and connectivity.") from None
