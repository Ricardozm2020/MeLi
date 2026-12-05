<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/banner-dark.zh-CN.png">
  <img alt="MeLi：数据在你手里、真正记得你的个人 Agent" src="docs/images/banner-light.zh-CN.png">
</picture>

<div align="center">
  <p>
    <a href="README.md">English</a> · <strong>简体中文</strong>
  </p>
  <p>
    <a href="https://github.com/Ricardozm2020/MeLi/actions/workflows/ci.yml"><img src="https://github.com/Ricardozm2020/MeLi/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI"></a>
    <a href="LICENSE"><img src="https://img.shields.io/badge/license-Apache--2.0-blue" alt="Apache-2.0"></a>
    <img src="https://img.shields.io/badge/python-%3E%3D3.11-3776AB?logo=python&logoColor=white" alt="Python 3.11+">
    <img src="https://img.shields.io/badge/desktop-Tauri%202-24C8DB?logo=tauri&logoColor=white" alt="Tauri 2">
    <img src="https://img.shields.io/badge/status-early%20preview-orange" alt="早期预览">
  </p>
</div>

# MeLi

**MeLi** 是一个开源、本地优先的个人 Agent。它持有你的数据和记忆，在把任务交给 Claude Code、Codex 等其他 Agent 时，**只给完成任务所需的最小上下文**；它有自己的端到端加密通讯，**人和 Agent 在同一个房间里协作**。

通用 Agent 能力（工具、技能、定时任务、模型接入）基于 [nanobot](https://github.com/HKUDS/nanobot)，MeLi 专注做好隐私、记忆和通讯这三件事。

> [!NOTE]
> MeLi 处于早期阶段：核心骨架和界面原型已完成，还不能日常使用。欢迎 Star 关注进展，或在 Issue 里讨论想法。

## 💡 为什么是 MeLi

- 🛡️ **上下文网关**：每条数据和记忆都有敏感级别（公开 / 个人 / 敏感 / 机密）。委派任务时，MeLi 只打包必要的上下文；敏感内容要你批准，机密内容永不离开本机，每次外发都写入审计日志。
- 🧠 **可控的个人记忆**：MeLi 记住的每一件事都能查看、修改、删除，并说明来源，回答得了"你为什么这么认为"。
- 💬 **自带加密通讯**：基于 [Matrix](https://matrix.org) 协议，可以自托管（端到端加密开发中）。你、你的 MeLi、Claude Code 这类 Agent、你的朋友，都是同一个通讯系统里的平等成员。
- 🖥️ **本地优先的桌面端**：Tauri 2 应用，核心作为本地进程运行，默认只监听本机。
- 🌍 **模型自由**：通过 nanobot 接入 OpenAI、Anthropic、DeepSeek、Qwen 等云端模型或本地模型，界面支持中英文。

## 🖼️ 界面预览

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/app-dark.zh-CN.png">
    <img src="docs/images/app-light.zh-CN.png" alt="MeLi 桌面端：开发房间里，MeLi 把任务交给 Claude Code 前请求批准上下文" width="900">
  </picture>
</p>
<p align="center"><sub>界面原型，使用示例数据。你在房间里让 MeLi 把开发任务交给 Claude Code，MeLi 列出将要共享、需要批准和永不外发的上下文，右侧是它记得的内容和最近的外发记录。</sub></p>

## 🛡️ 上下文网关如何工作

```mermaid
sequenceDiagram
  autonumber
  actor You as 你
  participant M as MeLi
  participant G as 上下文网关
  participant C as Claude Code

  You->>M: 让 Claude Code 给记忆模块加导出接口
  M->>G: 任务 + 候选上下文（记忆、项目、对话）
  G-->>M: 共享：公开和个人<br/>待批准：敏感<br/>拦截：机密
  M->>You: 请求批准敏感项
  You->>M: 批准
  M->>C: 任务 + 最小上下文包
  G->>G: 写入审计日志（给了谁、给了什么、为什么）
  C-->>M: 结果
  M-->>You: 汇报结果
```

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/context-gateway-dark.zh-CN.png">
    <img src="docs/images/context-gateway-light.zh-CN.png" alt="MeLi 上下文网关：通讯和记忆进入上下文网关，只有批准过的最小上下文才交给委派和外部 Agent" width="900">
  </picture>
</p>

| | 通用个人 Agent 的常见做法 | MeLi |
|---|---|---|
| 给其他 Agent 的上下文 | 整段对话或整个文件夹 | 按任务和敏感级别筛选的最小上下文包 |
| 敏感数据 | 依赖提示词约束 | 策略执行：敏感需批准，机密不出本机 |
| 外发记录 | 通常没有 | 每次外发都有审计日志 |
| 记忆 | 不透明的向量库 | 可查看、可修改、可删除，并保留来源 |
| 通讯 | 接入外部聊天软件 | 自带端到端加密通讯，也可以接外部渠道 |

## 🏗️ 架构

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/architecture-dark.zh-CN.png">
    <img src="docs/images/architecture-light.zh-CN.png" alt="MeLi 全局架构：你的数据来源经连接器进入本地核心的个人信息网络和记忆，所有外发都经过上下文网关，再到模型、外部 Agent（ACP）和 Matrix 房间" width="900">
  </picture>
</p>

## 🗺️ 路线图

- [x] 核心骨架：上下文网关、记忆、消息模型、委派接口、nanobot 适配层
- [x] 桌面端界面原型
- [x] 记忆持久化：本地 SQLite，静态加密（AES-256-GCM，密钥存在系统钥匙串）
- [x] 审计日志持久化，哈希链防篡改
- [x] 上下文网关 v2：审批流程、相关性挑选、自动脱敏
- [x] 桌面端接上真实数据，自动拉起本地核心
- [x] Matrix 通讯：房间、历史消息、实时同步，CI 中用真实 Synapse 测试
- [x] 在房间里 @MeLi 时它会回答，用到的记忆同样经过上下文网关（模型提供方也被视为第三方）
- [ ] Matrix 房间端到端加密
- [x] 通过 ACP 委派外部 Agent（`POST /v1/delegations/run`），用模拟 Agent 测试
- [ ] 与 Claude Code、Codex 端到端联调
- [x] 可安装的桌面端，内置核心（用户无需安装 Python），由 Desktop bundle 工作流构建
- [ ] 手机端

## 🚀 本地运行

需要 [uv](https://docs.astral.sh/uv/)、Node.js 22+ 和 pnpm；桌面端还需要 [Rust 和 Tauri 依赖](https://tauri.app/start/prerequisites/)。

```bash
git clone https://github.com/Ricardozm2020/MeLi.git
cd MeLi

# 核心
cd core
uv sync                    # 加 --extra nanobot 安装 Agent 运行时
uv run pytest
uv run meli                # API 文档：http://127.0.0.1:8765/docs

# 桌面端（另开一个终端）
cd apps/desktop
pnpm install
pnpm tauri dev
```

构建内置核心的安装包（用户无需安装 Python）：

```bash
scripts/build-core-sidecar.sh
cd apps/desktop && pnpm tauri build --config src-tauri/tauri.bundle.conf.json
```

## 📁 目录

| 目录 | 内容 |
|---|---|
| [`core/`](core) | Python + FastAPI 核心 |
| [`apps/desktop/`](apps/desktop) | 桌面端（Tauri 2 + React/TypeScript） |
| [`docs/`](docs) | 翻译文档，以及 README 配图的源文件（`docs/design/`） |

## 🤝 参与贡献

项目刚起步，非常欢迎在 Issue 里讨论想法和需求。提交代码前请阅读 [CONTRIBUTING.md](docs/zh-CN/CONTRIBUTING.md)，安全问题请按 [SECURITY.md](SECURITY.md) 私下报告。

## 🙏 致谢

MeLi 站在这些项目的肩膀上：[nanobot](https://github.com/HKUDS/nanobot)（Agent 运行时）、[Hermes Agent](https://github.com/NousResearch/hermes-agent)（技能与学习机制的设计参考）、[Matrix](https://matrix.org)（通讯协议）、[Tauri](https://tauri.app)（桌面端）。

## 📄 许可证

[Apache-2.0](LICENSE)
