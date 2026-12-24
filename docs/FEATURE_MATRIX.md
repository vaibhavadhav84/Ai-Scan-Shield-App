# Feature status and evidence

On 2026-12-23 the RMX3785 (Android 15) passed four UI checks and the expanded client/API journey. See [physical test evidence](TESTING.md) for native control coverage. The user confirmed a manual physical iPhone pass.

Statuses apply to the indicated scope; Tested API does not mean mobile/device/provider validation.

| Feature | Status | Platform / dependency | Evidence and limitation |
|---|---|---|---|
| Request recovery | Tested | Flutter widget | ApiPanel retry after a simulated offline error passed on 2026-12-22 |
| Onboarding | Tested | Flutter; None | First-use navigation passed on a physical Android phone |
| Accounts | Tested | Flutter/API; None | backend auth/reset/revocation plus real-backend Android emulator and iOS simulator sign-in/account-delete journey; local STARTTLS verification and reset passed, implicit TLS mocked, Android restart recovery and credential clearing passed, Gmail accepted both messages, receipt pending |
| Home | Tested | Flutter/API; None | summary API and home widget fixtures passed, device pending |
| SMS/text | Tested | Flutter/API; None | contextual rules + real-backend Android API journey; physical Android share import and SMS result passed |
| Email | Tested | Flutter/API; System file picker | EML multipart import passed via Android client, user confirmed native picker pass |
| URL | Tested | Flutter/API; None | parsing/private destination/provider failure tests; Web Risk and Safe Browsing adapter fixtures, quota cooldown and consent passed. Live key pending |
| Voice | Tested | Flutter/API; Microphone only on recording | invalid/missing-provider/mock-transcript tests; mocked permission and stop-on-navigation tests passed, Android permission and recording-ready UI observed, synthetic WAV picker and transcript exclusion passed, user confirmed microphone submission, on-device startup cleanup retest pending |
| Call details | Tested | Flutter/API; None | Physical Android client submitted a call description. No caller authentication |
| Results | Tested | Flutter/API; None | score/risk/evidence API; Android risk-label/icon/contrast test passed; physical Android SMS and voice results observed |
| History | Tested | Flutter/API; None | ownership/filter/deletion/retention API; cache/device pending |
| Alerts | Tested | Flutter/API; None | Preference API and physical Android client read state passed. No OS notifications |
| Feedback | Tested | Flutter/API; None | verdict/comment persistence + ownership API; mobile comments dialog implemented, device validation pending |
| Reports/admin | Tested | Flutter/API; Admin server role for review | duplicate/ownership/admin API; operational review pending |
| Profile/privacy | Tested | Flutter/API; Share sheet for export | export/account deletion/retention API; Android chooser opened and dismissed without sharing |
| Model training | Tested | Flutter/API; Administrator provisioning | held-out spam and separate SMS phishing experiments, model loading/hash test |
| Local/push notifications | Deferred | Selected service + runtime consent | In-app alerts only |
| Anonymous mode | Deferred | Abuse/privacy design | Sign-in required |
| Store release | Blocked | Signing and physical devices | iOS simulator build passed, distribution unverified |
| Production hosting/backups | In Progress | Owner deployment | Local PostgreSQL restore and direct TLS checks passed, production infrastructure pending |
| Future presentation integrations | Deferred | Roadmap dependencies | No live-call/deepfake/bank/cybercrime claims |
| Representative fraud evaluation | In Progress | Licensed representative labels | Single-source smishing split tested, independent campaign and multi-channel evidence pending |
