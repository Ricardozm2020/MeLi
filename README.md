# MeLi

[English](README.en.md)

**数据在你手里、真正记得你的中文个人 Agent。**

> 状态：早期骨架，尚不可用。欢迎关注和讨论。

MeLi 基于 [nanobot](https://github.com/HKUDS/nanobot) 的通用 Agent 能力，专注三件事：

- **上下文网关**：MeLi 持有你的数据和记忆，把任务交给 Claude Code、Codex 等其他 Agent 时，只给最小必要的上下文；敏感内容需要你批准，机密内容永不出本机，每次外发都有审计记录。
- **可控的个人记忆**：每条记忆都能查看、修改、删除，并说明来源。
- **自带通讯**：基于 Matrix 的端到端加密通讯，人和 Agent 在同一个房间里协作。

详见 [产品定位](docs/positioning.md) 和 [架构](docs/architecture.md)。

## 目录

| 目录 | 内容 |
|---|---|
| `core/` | Python + FastAPI 核心 |
| `apps/desktop/` | 桌面端（Tauri 2 + React/TypeScript） |
| `docs/` | 定位、架构、设计文档 |

## 本地运行

```bash
# 核心（需要 uv）
cd core
uv sync
uv run pytest
uv run meli            # http://127.0.0.1:8765/docs

# 桌面端（需要 pnpm 和 Rust，见 https://tauri.app/start/prerequisites/）
cd apps/desktop
pnpm install
pnpm tauri dev
```

## 许可证

[Apache-2.0](LICENSE)
