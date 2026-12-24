# 🛡️ Scan Shield — Complete Project Analysis

## Phase 2 · Provider integration

The backend supports Google Web Risk and Safe Browsing with per-request consent, quota cooldown and lexical fallback. SMTP supports implicit TLS and STARTTLS. Local checks passed 75 backend and 65 Flutter tests. Gmail accepted both verification and reset messages. [Live reputation checks](docs/CREDENTIAL_SETUP.md) still need an approved Google API configuration.

## Physical Android · 2026-12-23

The RMX3785 on Android 15 passed four UI tests and an expanded integration journey covering all five channels through the app client. The regular app also passed secure session recovery, SMS share import, WAV upload, voice result and export chooser checks. [Device evidence and outstanding checks](docs/TESTING.md) distinguish synthetic speech from live microphone submission. The user confirmed manual passes for microphone recording submission, the native email file picker and physical iPhone testing.

## Spec review · 2026-12-22

**Release status — Blocked.** The [acceptance criteria](docs/ACCEPTANCE_CRITERIA.md) require analyzer, build and device evidence. The current macOS run passed 63 Flutter tests after fixes. Flutter analysis is clean. All 59 backend tests passed. Android API 37 and iOS 27 virtual devices each passed five integration checks. Local speech, STARTTLS, PostgreSQL recovery and HTTPS checks passed. Physical devices, live providers and production infrastructure remain open.

| Requirement | Current evidence | Next acceptance check |
|---|---|---|
| Recover from failed requests | ApiPanel retry shows recovered data in the widget test | Exercise offline recovery against the running API |
| Record only with consent | Mocked permission completion behind Help starts no recording. Opening Help stops an active recording. | Verify denial, interruption and temporary file cleanup on physical devices |
| Preserve account isolation | Concurrent PostgreSQL accounts rejected cross-user reads and deletes | Verify account switching on physical devices |
| Explain detection limits | Rules work independently of optional services | Verify configured providers separately and evaluate representative fraud data before enabling ML |

See [verification checks](docs/TESTING.md) and the [release checklist](docs/RELEASE_CHECKLIST.md). Track each scope in the [feature matrix](docs/FEATURE_MATRIX.md). Remaining infrastructure and model work follows the [roadmap](docs/ROADMAP.md).

## Overview

**Scan Shield** is an AI-powered, privacy-conscious, multi-channel **fraud detection system**. Users manually submit SMS, email, URLs, voice transcripts, or call detail records for analysis. The app returns a 0–100 risk score with a `Safe / Suspicious / High Risk` label, evidence explanations, history, alerts, feedback, and privacy controls. There is **no automatic inbox/call monitoring**.

> [!IMPORTANT]
> This is a **development candidate**. Rules-based detection works without any API keys. ML stays disabled. Separate SMS spam and smishing experiments do not validate multi-channel fraud detection.

---

## 🏗️ Architecture

```mermaid
graph TD
    A["Flutter Mobile App\n(Android / iOS)"] -->|"HTTP /api/v1 (Dio)"| B["FastAPI Backend\n(Python 3.12)"]
    B --> C["SQLite (local dev)\nPostgreSQL (production)"]
    B --> D["Rules Engine\n(detectors/rules.py)"]
    B --> E["Optional ML Model\n(scikit-learn logistic regression)"]
    B --> F["Optional Providers\nGoogle Web Risk or Safe Browsing / SMTP / faster-whisper"]
    E -.->|"disabled by default"| B
    F -.->|"requires keys/config"| B
```

### Key Design Decisions
- **One service + one database** — No Redis, no background queues, no LLM required
- **Rules-first detection** — Works out of the box without any provider keys
- **Separation of concerns** — Rules, scoring, ML inference, and explanations are fully decoupled modules
- **No covert monitoring** — URLs are never fetched; no automatic audio retention; no inbox access
- **Privacy by design** — Opaque tokens, hashed passwords, cascade deletion, input bounds middleware

---

## 📁 Repository Structure (Monorepo)

| Directory | Purpose |
|---|---|
| [`backend/`](backend) | FastAPI API, SQLAlchemy models, Alembic migrations, detection engine, tests |
| [`mobile/`](mobile) | Flutter app (Android/iOS/Web), Riverpod state, GoRouter navigation |
| [`ml/`](ml) | Training scripts, data provenance, evaluation artifacts |
| [`docs/`](docs) | Specifications, verification and release records |
| [`infrastructure/`](infrastructure) | Docker/container definitions |
| [`scripts/`](scripts) | Admin, smoke tests, benchmark, branding, dataset prep |
| [`assets/`](assets) | SVG/PNG branding assets |
| [`.codex/`](.codex) | Engineering playbooks: agents, rules, skills, workflows, checklists |
| [`.github/workflows/`](.github) | CI pipeline |

---

## 🔙 Backend — FastAPI (`backend/`)

### Tech Stack
| Component | Technology |
|---|---|
| Framework | FastAPI `>=0.115` |
| Server | Uvicorn |
| ORM | SQLAlchemy 2.0 |
| Migrations | Alembic |
| Validation | Pydantic v2 + `pydantic-settings` |
| Auth | Argon2 hashed tokens (opaque access/refresh), rotate + revoke |
| Database (local) | SQLite |
| Database (prod) | PostgreSQL via `psycopg[binary]` |
| ML | scikit-learn 1.6.1, joblib, numpy, scipy |
| Speech (optional) | `faster-whisper` (local CPU, not bundled) |
| HTTP client | httpx |

### API Routes (`/api/v1`)
- **`auth`** — Register, login, token refresh, logout, revocation
- **`users`** — Profile, account deletion, privacy/data export
- **`scans`** — Multi-channel scan submission (SMS, email, URL, voice, call details), history, alerts, feedback
- **`reports`** — Admin report review, duplicate detection

### Backend Source Files
| File | Responsibility |
|---|---|
| [`main.py`](backend/app/main.py) | App factory, CORS, middleware, lifespan, health/ready endpoints |
| [`models.py`](backend/app/models.py) | SQLAlchemy ORM models |
| [`schemas.py`](backend/app/schemas.py) | Pydantic request/response schemas |
| [`security.py`](backend/app/security.py) | Token hashing, auth dependencies |
| [`middleware.py`](backend/app/middleware.py) | Input size bounds, rate limiting |
| [`scoring.py`](backend/app/scoring.py) | 0–100 risk score combination |
| [`explanations.py`](backend/app/explanations.py) | Evidence explanation templates |
| [`detectors/rules.py`](backend/app/detectors/rules.py) | Rule-based contextual fraud detection |
| [`ml/inference.py`](backend/app/ml/inference.py) | Optional ML inference (versioned, hash-verified joblib) |
| [`services/detection.py`](backend/app/services/detection.py) | Detection orchestrator |
| [`services/mail.py`](backend/app/services/mail.py) | Email delivery (SMTP) |
| [`services/providers.py`](backend/app/services/providers.py) | External reputation provider (Web Risk or Safe Browsing) |
| [`services/storage.py`](backend/app/services/storage.py) | Temporary audio file handling |

### Backend Tests (`backend/tests/`)
- `test_api.py` — Authentication, scans, history, feedback, reports, alerts, users
- `test_detection.py` — Scoring boundaries, safe messages, URL/email/audio edge cases
- `test_hardening.py` — Rate limits, body limits, malformed inputs, provider failures
- `test_provider_contracts.py` — Offline SMTP, speech and reputation boundaries
- `test_migrations_ml.py` — Alembic upgrade/downgrade, model integrity checks

**Result: 59 tests passed on 2026-12-22**

---

## 📱 Flutter Mobile App (`mobile/`)

### Tech Stack
| Component | Technology |
|---|---|
| Framework | Flutter (Dart SDK `^3.13.0`) |
| State Management | Riverpod `^3.0.0` |
| Navigation | GoRouter `^17.0.0` |
| HTTP | Dio `^5.9.0` (with serialized token refresh) |
| Secure Storage | `flutter_secure_storage ^10.0.0` |
| Local Cache | `sqflite ^2.4.0` (Android/iOS SQLite) |
| File Picking | `file_picker ^13.6.3` |
| Audio Recording | `record ^7.2.0` |
| SVG Assets | `flutter_svg ^2.2.0` |
| Sharing | `share_plus ^13.3.1` |
| Preferences | `shared_preferences ^2.5.0` |

### App Structure (`mobile/lib/`)
```
lib/
├── main.dart                    ← Entry point, ProviderScope setup
├── app/app.dart                 ← Root widget, GoRouter config, theme
├── core/
│   ├── api.dart                 ← Dio API client, token refresh
│   └── providers.dart           ← Riverpod providers
├── shared/widgets.dart          ← Shared components (Brand, EmptyState, RiskChip…)
└── features/
    ├── onboarding/              ← First-use flow
    ├── authentication/          ← Login/register/reset
    ├── dashboard/               ← Home screen with summary
    ├── scan/                    ← Scan submission (all channels)
    ├── results/                 ← Risk score display, evidence
    ├── history/                 ← Scan history
    ├── reports/                 ← User report management
    ├── account/                 ← Profile, help
```

### Platforms
- **Android** — Primary target; debug APK built (`artifacts/android/scan-shield-debug.apk`)
- **iOS** — Simulator build, UI and backend journey passed. User confirmed a physical iPhone pass. Signing remains pending
- **Web** — Scaffolded; Chrome test runner was blocked

---

## 🤖 ML Pipeline (`ml/`)

### Detection Workflow
```
Input text
  → NFKC Unicode + whitespace normalization
  → Remove duplicates / variable-number / URL templates
  → Discard conflicting template labels
  → Stratified 70/15/15 train/val/test split (deterministic)
  → TF-IDF unigrams + bigrams
  → Class-balanced Logistic Regression
  → Held-out evaluation
```

### Key Constraints
- Model is **disabled by default** (`MODEL_PATH` env var must be set)
- Only applicable to **SMS channel** currently
- Trained on UCI SMS Spam dataset (CC BY 4.0) — **spam ≠ fraud**
- Inference **never trains**; no user feedback auto-trains the model
- Artifacts are hash-verified (SHA-256 manifest); corrupted artifacts fail startup

### Training Commands
```powershell
python scripts/prepare_uci_dataset.py
python ml/training/train.py --dataset ml/data/uci_sms.csv --provenance ml/data/uci_provenance.json --output ml/artifacts/baseline.joblib
```

---

## 🔐 Security Model

| Concern | Mitigation |
|---|---|
| Authentication | Argon2-hashed opaque tokens, access/refresh rotation, revocation |
| Input validation | Pydantic bounded schemas, middleware request size limits |
| URL safety | URLs never fetched; optional Google Web Risk or Safe Browsing |
| Audio | PCM WAV only, max 10 MB/180s; validated before decode; deleted after processing |
| Data isolation | All records are user-owned; admin role for reports only |
| Logging | No raw scan content logged; secrets redacted at startup |
| Email attachments | Never executed |
| Rate limiting | Per-route database-backed rate limits in middleware |

---

## ✅ Feature Status Summary

| Feature | Status | Notes |
|---|---|---|
| Onboarding | ✅ Tested | Emulator navigation passed |
| Auth (login/register/delete) | ✅ Tested | Real-backend emulator journey passed |
| Home / Dashboard | ✅ Tested | Widget fixtures passed, device pending |
| SMS Scan | ✅ Tested | Rules + real-backend Android journey passed |
| Email Scan | ✅ Tested | Metadata/import; device pending |
| URL Scan | ✅ Tested | Rules; live reputation key not tested |
| Voice Scan | ✅ Tested | Local synthetic WAV passed, manual microphone submission passed |
| Call Details | 🟡 Implemented | Text engine reused |
| Scan Results | ✅ Tested | Risk label/icon/contrast emulator passed |
| History | ✅ Tested | API tests passed; device cache pending |
| Alerts | ✅ Tested | In-app only; no OS push notifications |
| Feedback | ✅ Tested | API + mobile UI done; device dialog pending |
| Reports/Admin | ✅ Tested | API done; operational review pending |
| Profile/Privacy | ✅ Tested | Export/delete API; device export pending |
| ML Model Training | ✅ Tested | Spam baseline and single-source smishing experiment |
| Push Notifications | ⏸️ Deferred | In-app alerts only |
| Anonymous Mode | ⏸️ Deferred | Sign-in required |
| Store Release / iOS | 🔴 Blocked | No signing, macOS required |
| Production Hosting | 🔲 Not Started | Docker definitions exist |
| Representative Fraud Data | 🔄 In Progress | Single-source smishing evaluation only |

---

## 🗺️ Roadmap (Priority Order)

1. **Physical-device testing** — recording, secure storage, share/export, accessibility
2. **Production infrastructure** — PostgreSQL, TLS, SMTP, backup/restore, hosting
3. **Representative fraud datasets** — validate FP/FN, calibrate model before enabling
4. **Speech inference** — test interrupted recording and cleanup
5. **Device notifications** — local push with permission/duplicate controls
6. **Reputation adapter** — approved commercial provider with quota monitoring
7. **Future (roadmap)** — Regional NLP, deepfake detection, live calls, browser extension, banking partners, federated learning

---

## ⚠️ Known Limitations

- English rules only — regional language coverage not validated
- Risk thresholds are **heuristics**, not calibrated fraud probabilities
- No real-time analysis, sender authentication, SPF/DKIM, or phone intelligence
- URLs never visited (no certificate/DNS/redirect analysis)
- Local speech model tested separately. No model bundled
- No OS push notifications (in-app alert records only)
- Local PostgreSQL and direct TLS tested. Hosting and Compose unverified
- Device retest of startup recording cleanup pending

---

## Development setup

Follow [development setup](docs/DEVELOPMENT_SETUP.md) for dependencies, migrations and local API startup. Run Flutter checks from `mobile/` and backend tests from `backend/`. See [testing](docs/TESTING.md) for command details and historical results.

## 📊 CI/CD

- GitHub Actions workflow: [`.github/workflows/ci.yml`](.github/workflows/ci.yml)
- Linting: `ruff` (backend, ml, scripts)
- Security audit: `pip-audit` (no known vulnerabilities as of last run)
- Docker: `docker-compose.yml` (PostgreSQL + API container; not locally executed)
