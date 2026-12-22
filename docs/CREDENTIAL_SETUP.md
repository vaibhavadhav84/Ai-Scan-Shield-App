# Credentials and providers
No provider credential is needed for local rules-only scans, accounts and SQLite.
Keep values in ignored backend/.env (Python) or root .env (Compose), or production secrets manager.
Never put a backend key into Flutter or paste production secrets into chat.

| Service | Purpose and setup | Variables | Need, cost, test and rotation |
|---|---|---|---|
| PostgreSQL operator | Create dedicated database/user with access only to application DB; no cluster admin | DATABASE_URL, Compose POSTGRES_PASSWORD | Required production; hosting costs chosen by owner; migrate + /ready; rotate password and reconnect |
| SMTP STARTTLS operator-selected service | Obtain sending-only SMTP credentials and approved sender; port 587; no mailbox-read permissions | SMTP_HOST/PORT/USER/PASSWORD, MAIL_FROM | Required production verification/reset; price depends on service; verify actual email receipt and one-time token; revoke sending credential and replace |
| Local faster-whisper | Install backend[voice], provision approved local model directory from its documented model source, review model license | SPEECH_MODEL_PATH | Optional voice upload; no API key, local CPU/disk cost; submit a consented PCM WAV and inspect transcript; replace/revoke model directory |
| Google Safe Browsing v4 | Enable API in a Google Cloud project, create server key restricted to that API and server source IP where possible | REPUTATION_PROVIDER=google-safe-browsing, REPUTATION_API_KEY | Optional noncommercial use; quota in Google console; known provider test URL via API with consent; rotate/revoke key in console |
| Android release signing | Owner-generated private keystore stored outside repo; signing-only access | Android signing config described in DEPLOYMENT | Required store distribution; store enrollment cost depends on platform; verify signed AAB; protect/rotate using store signing process |

Google Safe Browsing usage restrictions: https://developers.google.com/safe-browsing/v4/usage-limits
It is for noncommercial use; commercial deployment requires a separate approved Web Risk adapter.
No external credentials or live reputation or email accounts were used. Local STARTTLS and speech checks are documented in TESTING.md.
SMTP has no selected vendor; choose one and confirm sending limits, regional processing and cost
before enabling. Development registration returns a clearly marked verification token. Password
reset is unavailable without email delivery and never leaks a reset token to the requester.

Google Safe Browsing also requires REPUTATION_NONCOMMERCIAL_USE=true, and each URL request must explicitly set allow_external_reputation=true after user consent. Internal destinations are never sent.

## Local speech check on macOS · 2026-12-22

The ignored workspace directory `tmp/provider-check/whisper/` contains [Systran faster-whisper tiny.en](https://huggingface.co/Systran/faster-whisper-tiny.en) at revision `0d3d19a32d3338f10357c0889762bd8d64bbdeba` (MIT). The four files were checked against publisher metadata. The ignored `backend/.env` points to this local directory. No speech weights or audio are included in Git or the container.

For a fresh environment install the backend lock, then `python -m pip install -c backend/requirements.lock 'backend[voice]'` from the repository root. Put the absolute model directory in `SPEECH_MODEL_PATH` and start the API from backend. Use offline inference. The synthetic fixture was generated with `say -v Samantha -o example.aiff "Please send your password immediately or your bank account will be blocked."` then `afconvert -f WAVE -d LEI16@16000 -c 1 example.aiff example.wav`. Submit it through the authenticated voice endpoint. Check the immediate transcript and confirm that retrieving the saved scan omits it.

The local mail test used a loopback-only in-memory STARTTLS sink with a temporary certificate. It did not configure persistent delivery. Keep external reputation disabled until the project owner confirms eligible use and provisions the appropriate provider.
