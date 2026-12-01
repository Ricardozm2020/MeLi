# Architecture

[简体中文](zh-CN/architecture.md)

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/architecture-dark.png">
    <img src="images/architecture-light.png" alt="MeLi overall architecture" width="900">
  </picture>
</p>

```
apps/desktop  (Tauri 2: Rust + React/TypeScript)
   │  HTTP / WebSocket on 127.0.0.1
   ▼
core          (Python + FastAPI)
   ├── runtime/      nanobot adapter (optional dependency)
   ├── context/      context gateway: sensitivity levels, minimal context packages, audit log
   ├── memory/       personal memory you can view, edit and delete
   ├── delegation/   hands tasks to external agents over ACP (Claude Code, Codex, ...)
   └── messaging/    one message model for humans and agents + Transport abstraction (Matrix first)
```

## Context gateway

Everything that leaves MeLi, whether to a model, an external agent or a room, goes through the context gateway. It assigns each item one of four sensitivity levels, packs only the minimal context a task needs, asks for your approval before anything sensitive is shared, and writes every disclosure to the audit log.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/context-gateway-dark.png">
    <img src="images/context-gateway-light.png" alt="MeLi context gateway: messaging and memory feed the context gateway, which hands only approved, minimal context to delegation and external agents" width="900">
  </picture>
</p>

## Key decisions

- **The core does not depend on nanobot directly**: it goes through `runtime/`, so we can follow upstream releases and swap or add runtimes later.
- **Policy is separate from relevance**: `ContextBroker` only enforces the privacy policy; choosing which context a task needs is a separate step.
- **Nothing is sent until approved**: if any context is pending approval, `delegate()` does not call the external agent.
- **Localhost only**: the core binds to `127.0.0.1` by default, and CORS only allows the desktop app's origins.
- **The Rust layer owns local secrets**: it launches the core and keeps the data key in the OS keychain (passed to the core as `MELI_DATA_KEY`); messaging encryption will live here too.
- **Encrypted at rest, field by field**: memory content, evidence, tags, audit bodies and approval requests are AES-256-GCM encrypted with the row id as associated data; only ids, sensitivity levels and timestamps are in clear.

## Roadmap

- [x] Persistent memory: local SQLite, fields encrypted with AES-256-GCM
- [x] Persistent, hash-chained audit log (`GET /v1/audit/verify`)
- [x] Approval flow, relevance selection and redaction in the context gateway
- [x] Matrix transport (`MatrixTransport`), integration-tested against Synapse (`scripts/dev-synapse.sh`)
- [ ] End-to-end encryption (vodozemac in the Rust layer)
- [x] ACP client: permission requests rejected by default, file access limited to the session directory
- [ ] Verified end to end with Claude Code and Codex
- [x] Desktop app launches the core; data key kept in the OS keychain
- [x] TypeScript client generated from OpenAPI (`scripts/gen-api.sh`, checked in CI)
- [x] Core bundled into the desktop app as a PyInstaller sidecar (`scripts/build-core-sidecar.sh`, `Desktop bundle` workflow)
- [x] Desktop UI prototype (sample data, English and Chinese)
