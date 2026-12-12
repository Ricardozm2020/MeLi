# Changelog

All notable changes are listed here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project will use [Semantic Versioning](https://semver.org/) from its first release.

## [Unreleased]

### Changed

- Replaced the room prototype with an independent personal task API and bilingual desktop panel.
- Introduced an encrypted personal workspace, durable decisions and offline scenario replay.

- Added macOS isolation for versioned unittest receipts, offline Python patch suggestions and independent syntax review.
- Added opt-in background checks for deadlines, event files and anonymous public GitHub PR status.
- Added fresh-wheel acceptance checks for review, withdrawal, local process ownership and legacy directory isolation.

## Previous prototype (664e8a5)

- Context gateway: four sensitivity levels, minimal context packages, approval flow (/v1/delegations/prepare, /v1/approvals), relevance selection, automatic redaction of keys, tokens and contact details
- Encrypted local storage: memories, audit log and approvals in SQLite with AES-256-GCM field encryption; data key in the OS keychain
- Hash-chained audit log with GET /v1/audit/verify
- Delegation to external agents over ACP (/v1/delegations/run), with permission requests rejected by default and file access limited to the session directory
- Matrix messaging: rooms, history and live sync (Matrix transport), integration-tested against Synapse
- Desktop app (Tauri 2): live memories, approvals and audit; launches the local core; English and Chinese UI
- MeLi answers in rooms when mentioned; the memories it uses go through the context gateway with the model provider as recipient
- Desktop pages for memory, disclosures and settings
- Installable desktop app with the core bundled as a sidecar (`Desktop bundle` workflow); falls back to a 0600 key file when no OS keychain is available
- Typed TypeScript client generated from the core's OpenAPI schema
