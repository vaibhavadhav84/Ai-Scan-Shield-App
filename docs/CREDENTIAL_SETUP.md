# Credentials and providers
No provider credential is needed for local rules-only scans, accounts and SQLite.
Keep values in ignored backend/.env (Python) or root .env (Compose), or production secrets manager.
Never put a backend key into Flutter or paste production secrets into chat.

| Service | Purpose and setup | Variables | Need, cost, test and rotation |
|---|---|---|---|
| PostgreSQL operator | Create dedicated database/user with access only to application DB; no cluster admin | DATABASE_URL, Compose POSTGRES_PASSWORD | Required production; hosting costs chosen by owner; migrate + /ready; rotate password and reconnect |
| SMTP operator-selected service | Obtain sending-only SMTP credentials and approved sender; port 587 or implicit TLS on 465; no mailbox-read permissions | SMTP_HOST/PORT/USER/PASSWORD, MAIL_FROM | Required production verification/reset; price depends on service; verify actual email receipt and one-time token; revoke sending credential and replace |
| Local faster-whisper | Install backend[voice], provision approved local model directory from its documented model source, review model license | SPEECH_MODEL_PATH | Optional voice upload; no API key, local CPU/disk cost; submit a consented PCM WAV and inspect transcript; replace/revoke model directory |
| Google Safe Browsing v4 | Enable API in a Google Cloud project, create server key restricted to that API and server source IP where possible | REPUTATION_PROVIDER=google-safe-browsing, REPUTATION_API_KEY | Optional noncommercial use; quota in Google console; known provider test URL via API with consent; rotate/revoke key in console |
| Android release signing | Owner-generated private keystore stored outside repo; signing-only access | Android signing config described in DEPLOYMENT | Required store distribution; store enrollment cost depends on platform; verify signed AAB; protect/rotate using store signing process |

Google Safe Browsing usage restrictions: https://developers.google.com/safe-browsing/v4/usage-limits
It is for noncommercial use; use the Web Risk adapter for an approved commercial configuration.
Gmail was tested with smtp.gmail.com on port 587, STARTTLS, and an app password stored only in the ignored local configuration. Use SMTP_PASSWORD for the app password, MAIL_FROM for the sender address and MAIL_FROM_NAME for the display name. Confirm production sending limits and rotate credentials before deployment. With SMTP configured, registration sends real mail even in development. Only development without SMTP returns a local verification token. Password
reset is unavailable without email delivery and never leaks a reset token to the requester.

Google Safe Browsing also requires REPUTATION_NONCOMMERCIAL_USE=true, and each URL request must explicitly set allow_external_reputation=true after user consent. Internal destinations are never sent.

## Local speech check on macOS · 2026-12-22

The ignored workspace directory `tmp/provider-check/whisper/` contains [Systran faster-whisper tiny.en](https://huggingface.co/Systran/faster-whisper-tiny.en) at revision `0d3d19a32d3338f10357c0889762bd8d64bbdeba` (MIT). The four files were checked against publisher metadata. The ignored `backend/.env` points to this local directory. No speech weights or audio are included in Git or the container.

For a fresh environment install the backend lock, then `python -m pip install -c backend/requirements.lock 'backend[voice]'` from the repository root. Put the absolute model directory in `SPEECH_MODEL_PATH` and start the API from backend. Use offline inference. The synthetic fixture was generated with `say -v Samantha -o example.aiff "Please send your password immediately or your bank account will be blocked."` then `afconvert -f WAVE -d LEI16@16000 -c 1 example.aiff example.wav`. Submit it through the authenticated voice endpoint. Check the immediate transcript and confirm that retrieving the saved scan omits it.

The local mail test used a loopback-only in-memory STARTTLS sink with a temporary certificate. It did not configure persistent delivery. Keep external reputation disabled until the project owner confirms eligible use and provisions the appropriate provider.

## Phase 2 provider verification

Use an approved staging mailbox, sending identity and server-restricted Google key. Keep credentials in the ignored backend/.env for local checks or inject them through a deployment secret manager. Never ship them with Flutter. Rotate keys by replacing the injected value, restarting workers, verifying with the new key and revoking the old one.

- Configure SMTP_HOST, SMTP_PORT and MAIL_FROM. Use SMTP_USER and SMTP_PASSWORD together when the relay needs authentication. Port 465 uses implicit TLS. Other ports, including 587, require STARTTLS. Set PHASE2_TEST_RECIPIENT to a dedicated mailbox you control.
- In your staging Google Cloud project, [verify billing and enable the Web Risk API](https://docs.cloud.google.com/web-risk/docs/using-sample-app). In [Credentials](https://console.cloud.google.com/apis/credentials), create an API key, restrict it to Web Risk API, then store it in the existing REPUTATION_API_KEY entry of backend/.env. Restart the API process after changing configuration.
- For [Google Web Risk Lookup](https://cloud.google.com/web-risk/docs/lookup-api), enable the API and set REPUTATION_PROVIDER=google-web-risk and REPUTATION_API_KEY. Confirm billing and quota before running live checks. For noncommercial Safe Browsing only, use google-safe-browsing with the acknowledgement above. Leave disabled for local-only analysis.
- Run these commands from backend with the project virtual environment active. The first checks configuration only. The second sends Google's fixed test URI as data to the selected provider. The third sends two real messages, so only use an approved test mailbox.

```sh
python -m app.provider_check
python -m app.provider_check --lookup
python -m app.provider_check --send-test-mail
```

Enter each code at the hidden terminal prompt. Never paste codes into chat. The mail command migrates a temporary SQLite database, exercises registration, verification, password reset and login through the app, rejects replays and discards that database on exit. If a code never arrives, cancel the command and check relay delivery records. The lookup expects a threat match and never opens the test target. A configured flag alone cannot establish delivery or provider availability.
