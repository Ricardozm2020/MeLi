# Architecture

[简体中文](zh-CN/architecture.md)

```
apps/desktop  (Tauri 2: Rust + React/TypeScript)
   │  HTTP / WebSocket on 127.0.0.1
   ▼
core          (Python + FastAPI)
   ├── runtime/      nanobot adapter (optional dependency)
   ├── context/      context gateway: sensitivity levels, minimal context packages, audit log
   ├── memory/       personal memory you can view, edit and delete
   ├── delegation/   hands tasks to external agents (Claude Code and Codex over ACP, planned)
   └── messaging/    one message model for humans and agents + Transport abstraction (Matrix first)
```

## Key decisions

- **The core does not depend on nanobot directly**: it goes through `runtime/`, so we can follow upstream releases and swap or add runtimes later.
- **Policy is separate from relevance**: `ContextBroker` only enforces the privacy policy; choosing which context a task needs is a separate step.
- **Nothing is sent until approved**: if any context is pending approval, `delegate()` does not call the external agent.
- **Localhost only**: the core binds to `127.0.0.1` by default, and CORS only allows the desktop app's origins.
- **The Rust layer owns local secrets**: launching the core, the OS keychain, and messaging encryption.

## Roadmap

- [ ] Persistent memory: local SQLite, encrypted at rest
- [ ] Persistent audit log and an audit browser in the desktop app
- [ ] Matrix transport (end-to-end encrypted)
- [ ] Delegation over ACP: Claude Code, Codex
- [ ] Desktop app launches the core as a sidecar
- [ ] TypeScript client generated from OpenAPI
- [x] Desktop UI prototype (sample data, English and Chinese)
