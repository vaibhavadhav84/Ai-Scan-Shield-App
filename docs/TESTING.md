# Candidate verification · 2026-12-22

macOS arm64, Python 3.12.16, PostgreSQL 18.4, Flutter 3.50.3 stable. The October results below are historical.

| Area | Observed result |
|---|---|
| Mobile | `flutter analyze --no-pub` found no issues. `flutter test --no-pub --reporter expanded` passed 63 tests. Includes retry recovery, mocked recorder lifecycle, navigation and three bounded file selection tests. |
| Formatting | `dart format lib test integration_test` checked 24 files. Ruff lint and format checks passed across 43 Python files. |
| Backend | From backend, `../.venv/bin/python -m pytest -q` passed 59 tests. Includes ownership, expiry, revocation, retention, migration, validation, provider contracts and ML integrity. Final run warned about SciPy optimizer options deprecated by the pinned scikit-learn implementation. |
| Dependencies | Initial audit flagged certifi, dnspython, filelock and opentelemetry-api. After updating, `pip-audit --disable-pip --no-deps -r backend/requirements.lock` and `pip-audit --local` found no known vulnerabilities. [Lock report](dependency-audit.json). |
| Database | In a private disposable cluster, Alembic upgrade head, downgrade base and upgrade head passed. HTTP smoke passed on loopback port 18080 with temporary accounts. Two concurrent accounts saw only their own scans. Cross-user GET and DELETE returned 404. |
| Recovery | `pg_dump -Fc` and `pg_restore -e` into a second database recovered both scans. After backdating one, `python -m app.cli purge` retained just the recent scan. A separate OpenSSL CMS encrypted local backup restored two scans. Off-site recovery and deletion reconciliation remain open. |
| HTTPS | Local production-mode Uvicorn with a temporary trusted test certificate returned 200 for health and readiness. SMTP configuration for this probe was a placeholder. Trusted loopback forwarding returned 200 with the HTTPS scheme and 400 without it. No production proxy, Docker, signing or public rollout tested. |
| Speech | A synthetic English WAV generated locally with macOS say and afconvert passed the voice API using faster-whisper 1.2.1, PyAV 16.1.0 and local tiny.en on CPU. The expected keyword appeared, the result was High Risk and the stored scan excluded the transcript. No microphone or audio accuracy claim. |
| Email | Production-mode API with PostgreSQL and a local aiosmtpd STARTTLS sink received verification and password-reset mail. Both tokens worked once and replay returned 400. No external recipient, authenticated relay or inbox delivery tested. |
| Reputation | Mocked consent, private destination exclusion, provider failures, listed/unlisted and malformed response cases passed. Live API key and permitted use remain unverified. |
| ML | [SMS phishing evaluation](MODEL_EVALUATION.md) reproduced byte-identical aggregate reports twice. No production ML enabled. |

## Mobile integration

Use `flutter test --no-pub -d DEVICE --dart-define=API_BASE_URL=BASE integration_test/ui_test.dart integration_test/backend_journey_test.dart --reporter expanded` from mobile. Run one platform at a time because Flutter shares generated test entry points. The local PostgreSQL API used port 18080 with `http://10.0.2.2:18080/api/v1` on Android and `http://127.0.0.1:18080/api/v1` on iOS. After the plugin updates, the Pixel 6a emulator (Android API 37) and iPhone 17e simulator (iOS 27) each passed four UI checks and the account, scan, history, feedback, report and deletion journey. Separate main-target builds passed with `flutter build apk --debug --no-pub` and `flutter build ios --simulator --debug --no-pub --dart-define=API_BASE_URL=http://127.0.0.1:8000/api/v1`. With signing variables unset, `./gradlew :app:bundleRelease --offline --dry-run` refused to proceed as intended. Physical phones were absent from Flutter discovery.

# Historical verification, 2026-10-10
| Check | Observed result |
|---|---|
| Backend pytest | 51 passed; one Starlette httpx deprecation warning |
| Alembic | Local SQLite upgrade succeeded; upgrade/downgrade exercised in automated tests |
| Backend live HTTP | Health/readiness/register/verify/login/scan/history/feedback/report/delete passed; disposable account removed |
| Ruff lint/format | Passed on backend, ML and project scripts |
| Flutter analyzer | No issues found |
| Android API integration | Passed on headless Pixel 5, Android API 36 emulator, using real local backend |
| Android UI/widget integration | 4 passed on Android API 36 emulator; observed teardown failure fixed and rerun passed |
| Debug APK | Succeeded: flutter build apk --debug, main.dart application target, 408.3s; artifacts/android/scan-shield-debug.apk |
| Native Windows Flutter widget runner | Blocked by Windows Application Control |
| Chrome widget runner | Did not finish loading; terminated; no passing results claimed |
| Project skills | All seven passed the bundled quick validator |
| Dependency audit | pip-audit final pinned lock: no known vulnerabilities; machine-readable report in docs/dependency-audit.json |
| Model training/evaluation | Executed; held-out SMS spam report, not fraud accuracy |
| Docker/PostgreSQL | Not executed; Docker unavailable locally |
| iOS/physical Android | Not executed; macOS/device verification required |
| Real SMTP/reputation/speech | Not executed; no provider credentials or local speech model supplied |

Reproduce from root:
```powershell
.\.venv\Scripts\python.exe -m ruff check backend ml scripts
.\.venv\Scripts\python.exe -m ruff format --check backend ml scripts
Set-Location backend
..\.venv\Scripts\python.exe -m pytest -q
..\.venv\Scripts\python.exe -m alembic upgrade head
```
From mobile: `flutter analyze`, `flutter test`, `flutter test -d <device> integration_test`,
and `flutter build apk --debug`. Integration tests need a running development API at
API_BASE_URL (Android emulator default http://10.0.2.2:8000/api/v1).
Tests create/delete disposable accounts. UI tests also run on Android through
integration_test/ui_test.dart to avoid the blocked native Windows test executable.
The HTTP script is `python scripts/smoke_http.py`; it expects local loopback port 8000.
The rules benchmark in docs/benchmark.json covers inference only, not API/database/load.
Backend cases cover scoring boundaries, safe messages, invalid/private URLs, contextual scams,
email import/metadata, authentication/ownership/revocation/refresh, feedback/report duplicates,
alerts/preferences, cascade deletion, retention, rate/body limits, malformed audio,
provider failure/consent, startup secret redaction, migrations and model integrity.
