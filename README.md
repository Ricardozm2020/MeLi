<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/banner-dark.png">
  <img alt="MeLi: your data stays yours, your agent remembers you" src="docs/images/banner-light.png">
</picture>

<div align="center">
  <p>
    <strong>English</strong> · <a href="README.zh-CN.md">简体中文</a>
  </p>
  <p>
    <a href="https://github.com/Ricardozm2020/MeLi/actions/workflows/ci.yml"><img src="https://github.com/Ricardozm2020/MeLi/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI"></a>
    <a href="LICENSE"><img src="https://img.shields.io/badge/license-Apache--2.0-blue" alt="Apache-2.0"></a>
    <img src="https://img.shields.io/badge/python-%3E%3D3.11-3776AB?logo=python&logoColor=white" alt="Python 3.11+">
    <img src="https://img.shields.io/badge/desktop-Tauri%202-24C8DB?logo=tauri&logoColor=white" alt="Tauri 2">
    <img src="https://img.shields.io/badge/status-early%20preview-orange" alt="Early preview">
  </p>
</div>

# MeLi

**MeLi** is an open-source, local-first personal AI agent. It holds your data and memory, and when it hands work to other agents such as Claude Code or Codex, it **shares only the minimal context the task needs**. It comes with its own end-to-end encrypted messaging, where **humans and agents collaborate in the same rooms**.

General agent capabilities (tools, skills, scheduled tasks, model access) come from [nanobot](https://github.com/HKUDS/nanobot). MeLi focuses on doing three things well: privacy, memory and messaging.

> [!NOTE]
> MeLi is at an early stage. The core skeleton and a UI prototype are in place, but it is not ready for daily use yet. Star the repo to follow along, or open an issue to share ideas.

## 💡 Why MeLi

- 🛡️ **Context gateway**: every piece of data and memory has a sensitivity level (public, personal, sensitive, secret). When delegating, MeLi packages only what the task needs. Sensitive items wait for your approval, secrets never leave your machine, and every disclosure is written to an audit log.
- 🧠 **Inspectable memory**: everything MeLi remembers can be viewed, edited and deleted, together with where it came from, so it can always answer "why do you think that?".
- 💬 **Built-in encrypted messaging**: built on the [Matrix](https://matrix.org) protocol and self-hostable (end-to-end encryption is in progress). You, your MeLi, agents like Claude Code, and your friends are equal members of one messaging system.
- 🖥️ **Local-first desktop app**: a Tauri 2 app. The core runs as a local process and only listens on localhost by default.
- 🌍 **Any model, any language**: use OpenAI, Anthropic, DeepSeek, Qwen or local models through nanobot. The UI ships in English and Chinese.

## 🖼️ Preview

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/app-dark.png">
    <img src="docs/images/app-light.png" alt="MeLi desktop: before handing a task to Claude Code, MeLi asks you to approve the context it will share" width="900">
  </picture>
</p>
<p align="center"><sub>UI prototype with sample data. In a project room you ask MeLi to hand a task to Claude Code. MeLi lists what it will share, what needs your approval and what never leaves; on the right are its memories and recent disclosures.</sub></p>

## 🛡️ How the context gateway works

```mermaid
sequenceDiagram
  autonumber
  actor You
  participant M as MeLi
  participant G as Context gateway
  participant C as Claude Code

  You->>M: Ask Claude Code to add a memory export endpoint
  M->>G: Task + candidate context (memory, project, chat)
  G-->>M: Share: public and personal<br/>Pending: sensitive<br/>Blocked: secret
  M->>You: Ask to approve the sensitive item
  You->>M: Approve
  M->>C: Task + minimal context package
  G->>G: Write audit log (who, what, why)
  C-->>M: Result
  M-->>You: Report back
```

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/context-gateway-dark.png">
    <img src="docs/images/context-gateway-light.png" alt="MeLi context gateway: messaging and memory feed the context gateway, which hands only approved, minimal context to delegation and external agents" width="900">
  </picture>
</p>

| | Typical personal agent | MeLi |
|---|---|---|
| Context given to other agents | The whole chat or a whole folder | A minimal package, filtered by task and sensitivity |
| Sensitive data | Guarded by prompt instructions | Enforced by policy: sensitive needs approval, secrets never leave |
| Record of what was shared | Usually none | An audit log entry for every disclosure |
| Memory | An opaque vector store | Viewable, editable, deletable, with provenance |
| Messaging | Bridges to third-party chat apps | Its own E2EE messaging, with bridges as an option |

## 🏗️ Architecture

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/architecture-dark.png">
    <img src="docs/images/architecture-light.png" alt="MeLi overall architecture: your data sources flow through connectors into the information network and memory inside the local core; everything that leaves goes through the context gateway to models, external agents (ACP) and Matrix rooms" width="900">
  </picture>
</p>

## 🗺️ Roadmap

- [x] Core skeleton: context gateway, memory, message model, delegation interface, nanobot adapter
- [x] Desktop UI prototype (English and Chinese)
- [x] Persistent memory: local SQLite, encrypted at rest (AES-256-GCM, key in the OS keychain)
- [x] Persistent, hash-chained audit log
- [x] Context gateway v2: approval flow, relevance selection, automatic redaction
- [x] Desktop app on live data, launches the local core
- [x] Matrix messaging: rooms, history and live sync, tested against a real Synapse in CI
- [x] MeLi answers in rooms when mentioned, with its own memories passed through the gateway (the model provider is treated as a third party)
- [ ] End-to-end encryption for Matrix rooms
- [x] Delegation over ACP (`POST /v1/delegations/run`), tested against a mock agent
- [ ] Verified end to end with Claude Code and Codex
- [x] Installable desktop app with the core bundled (no Python needed); built by the "Desktop bundle" workflow
- [ ] Mobile

## 🚀 Run locally

Requires [uv](https://docs.astral.sh/uv/), Node.js 22+ and pnpm. The desktop app also needs [Rust and the Tauri prerequisites](https://tauri.app/start/prerequisites/).

```bash
git clone https://github.com/Ricardozm2020/MeLi.git
cd MeLi

# Core
cd core
uv sync                    # add --extra nanobot for the agent runtime
uv run pytest
uv run meli                # API docs at http://127.0.0.1:8765/docs

# Desktop (in another terminal)
cd apps/desktop
pnpm install
pnpm tauri dev
```

To build an installer with the core bundled (no Python needed by users):

```bash
scripts/build-core-sidecar.sh
cd apps/desktop && pnpm tauri build --config src-tauri/tauri.bundle.conf.json
```

## 📁 Layout

| Path | What's inside |
|---|---|
| [`core/`](core) | Python + FastAPI core |
| [`apps/desktop/`](apps/desktop) | Desktop app (Tauri 2 + React/TypeScript) |
| [`docs/`](docs) | Translations and the sources of the README images (`docs/design/`) |

## 🤝 Contributing

MeLi has just started, and ideas and use cases are very welcome in Issues. Please read [CONTRIBUTING.md](CONTRIBUTING.md) before sending code, and report security issues privately as described in [SECURITY.md](SECURITY.md).

## 🙏 Acknowledgements

MeLi stands on the shoulders of [nanobot](https://github.com/HKUDS/nanobot) (agent runtime), [Hermes Agent](https://github.com/NousResearch/hermes-agent) (design reference for skills and learning), [Matrix](https://matrix.org) (messaging protocol) and [Tauri](https://tauri.app) (desktop app).

## 📄 License

[Apache-2.0](LICENSE)
