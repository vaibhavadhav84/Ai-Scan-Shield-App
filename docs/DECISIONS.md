# Architectural decisions
2026-10-10: Flutter/FastAPI monorepo matches source mobile/API requirements. Riverpod, GoRouter,
Dio and secure storage resolved to versions compatible with installed Flutter 3.41.4.
SQLAlchemy 2.0.48, NumPy 2.2.6, SciPy 1.15.3 and sklearn 1.6.1 are pinned after Windows
Application Control blocked newer extension binaries. Security policy remains enabled.
SQLite is developer convenience; PostgreSQL is a production gate. No Redis/queue is required
for bounded synchronous text scans. Local speech is optional, with further isolation needed.
Opaque revocable tokens simplify session invalidation and need no shared signing secret.
Metadata-only history deliberately omits exact phrase evidence and original content to reduce
retention risk; explanations describe observable patterns without storing the submitted phrase.
Lexical-only URL analysis avoids SSRF; a fixed reputation API provides opt-in outside evidence.
Scoring deduplicates rule codes and takes max(rule score, optional model contribution) to avoid
adding correlated signals. Boundaries 30/70 match source and are configurable.
Original vector logo avoids copied branding. .codex role files are documented contracts;
AGENTS.md is runtime instruction entry point. No invented agent configuration or launch claims.

## 2026-12-22

Flutter 3.50.3 flagged 16 Material imports. The client now uses material_ui, built-in Kotlin with AGP 9.3.1 and Gradle 9.5.0, and Swift Package Manager with iOS 15 minimum. The updated picker can return a URI without a known size. Restrict the source before reading and enforce the actual byte limit while streaming.

SciPy 1.17.1 replaced 1.15.3 after a native library loading failure on macOS arm64. Recheck Windows before distribution. Pin optional faster-whisper 1.2.1 with PyAV 16.1.0 because PyAV 19.1.0 rejected the decoder's metadata_errors argument in the synthetic voice check.
