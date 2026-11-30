<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/banner-dark.png">
  <img alt="MeLi: a personal agent that keeps your data in your hands and actually remembers you" src="docs/images/banner-light.png">
</picture>

<div align="center">
  <p>
    <a href="README.md">简体中文</a> · <strong>English</strong>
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

**MeLi** is an open-source, local-first personal agent. It holds your data and memory, and when it hands work to other agents such as Claude Code or Codex, it **shares only the minimal context the task needs**. It has its own end-to-end encrypted messaging where **humans and agents collaborate in the same rooms**.

General agent capabilities (tools, skills, scheduled tasks, model access) come from [nanobot](https://github.com/HKUDS/nanobot). MeLi focuses on privacy, memory and messaging.

> [!NOTE]
> MeLi is at an early stage: the core skeleton and a UI prototype are in place, but it is not ready for daily use yet. Star the repo to follow along, or open an issue to discuss ideas.

## 💡 Why MeLi

- 🛡️ **Context gateway**: every piece of data and memory has a sensitivity level (public / personal / sensitive / secret). When delegating, MeLi packages only what is needed; sensitive items need your approval, secrets never leave your machine, and every disclosure is audited.
- 🧠 **Inspectable memory**: everything MeLi remembers can be viewed, edited and deleted, with its provenance, so it can answer "why do you think that?".
- 💬 **Built-in encrypted messaging**: built on the [Matrix](https://matrix.org) protocol and self-hostable. You, your MeLi, agents like Claude Code, and your friends are equal members of the same messaging system.
- 🖥️ **Local-first desktop app**: a Tauri 2 app; the core runs as a local process and only listens on localhost by default.
- 🇨🇳 **Chinese-first**: UI and docs are primarily in Chinese, with DeepSeek, Qwen and local models supported.

## 🖼️ Preview

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/app-dark.png">
    <img src="docs/images/app-light.png" alt="MeLi desktop: MeLi asks for approval before sharing context with Claude Code" width="900">
  </picture>
</p>
<p align="center"><sub>UI prototype with sample data. In a project room, MeLi prepares to hand a task to Claude Code and lists what it will share, what needs your approval, and what never leaves.</sub></p>

## 🛡️ How the context gateway works

```mermaid
sequenceDiagram
  autonumber
  actor You
  participant M as MeLi
  participant G as Context gateway
  participant C as Claude Code

  You->>M: Ask Claude Code to add a memory export API
  M->>G: Task + candidate context (memory, project, chat)
  G-->>M: Share: public and personal<br/>Pending: sensitive<br/>Blocked: secret
  M->>You: Ask to approve sensitive items
  You->>M: Approve
  M->>C: Task + minimal context package
  G->>G: Write audit log (who, what, why)
  C-->>M: Result
  M-->>You: Report back
```

## 🏗️ Architecture

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/architecture-dark.png">
    <img src="docs/images/architecture-light.png" alt="MeLi architecture" width="900">
  </picture>
</p>

See [docs/architecture.md](docs/architecture.md) and [docs/positioning.md](docs/positioning.md) (Chinese).

## 🗺️ Roadmap

- [x] Core skeleton: context gateway, memory, message model, delegation interface, nanobot adapter
- [x] Desktop UI prototype
- [ ] Persistent memory: local SQLite, encrypted at rest
- [ ] Persistent audit log and browser
- [ ] Matrix messaging (end-to-end encrypted)
- [ ] Delegation to Claude Code and Codex over ACP
- [ ] Desktop app launches the local core
- [ ] Mobile

## 🚀 Run locally

Requires [uv](https://docs.astral.sh/uv/), Node.js 22+ and pnpm; the desktop app also needs [Rust and the Tauri prerequisites](https://tauri.app/start/prerequisites/).

```bash
git clone https://github.com/Ricardozm2020/MeLi.git
cd MeLi/core && uv sync && uv run pytest && uv run meli
cd ../apps/desktop && pnpm install && pnpm tauri dev
```

## 🙏 Acknowledgements

[nanobot](https://github.com/HKUDS/nanobot) · [Hermes Agent](https://github.com/NousResearch/hermes-agent) · [Matrix](https://matrix.org) · [Tauri](https://tauri.app)

## 📄 License

[Apache-2.0](LICENSE)
