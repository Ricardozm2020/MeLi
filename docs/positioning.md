# Positioning

[简体中文](zh-CN/positioning.md)

**In one line**: a personal AI agent that keeps your data in your hands and actually remembers you.

MeLi does not rebuild general agent capabilities (tool use, skills, scheduled tasks, model access). Those come from [nanobot](https://github.com/HKUDS/nanobot), with [Hermes Agent](https://github.com/NousResearch/hermes-agent) as a design reference for skills and learning. MeLi aims to be the best at three things.

## 1. Privacy and on-demand context (the context gateway)

In real life a personal agent often hands work to other agents, for example asking Claude Code or Codex to write code. MeLi is the only holder of your data and memory, and it decides what the other agent gets to see:

- Every piece of data and memory has a sensitivity level: public, personal, sensitive, secret
- A delegated task gets only the minimal context it needs; sensitive items need your approval; secrets never leave your machine
- Every disclosure is written to an audit log: who received what, and why

## 2. Memory you control

Memory is not an opaque vector store. Every memory can be viewed, edited and deleted, and keeps its provenance (why MeLi believes it).

## 3. Built-in messaging

MeLi has its own end-to-end encrypted messaging instead of only bridging to third-party chat apps. Humans and agents are equal participants: you, your MeLi, other agents and your friends can talk and work together in the same room.

- v1 is built on the [Matrix](https://matrix.org) protocol (the one behind Element): mature encryption, group chats, multiple devices, self-hostable
- The protocol sits behind a `Transport` abstraction, so a high-privacy mode such as SimpleX can be added later
- We do not invent our own cryptography

## Platforms

- Desktop first (Tauri 2). The Python core runs as a local process and only listens on localhost by default
- No native mobile app in v1
