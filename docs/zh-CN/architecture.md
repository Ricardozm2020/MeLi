# 架构

[English](../architecture.md)

```
apps/desktop  (Tauri 2: Rust + React/TypeScript)
   │  HTTP / WebSocket on 127.0.0.1
   ▼
core          (Python + FastAPI)
   ├── runtime/      nanobot 适配层（可选依赖）
   ├── context/      上下文网关：敏感级别、最小上下文包、审计日志
   ├── memory/       可查看、可修改、可删除的个人记忆
   ├── delegation/   通过 ACP 把任务委派给外部 Agent（Claude Code、Codex 等）
   └── messaging/    统一消息模型 + Transport 抽象（Matrix 为第一个实现）
```

## 关键设计

- **核心不直接依赖 nanobot**：通过 `runtime/` 适配，方便跟进上游，也便于以后替换或增加运行时。
- **策略与相关性分离**：`ContextBroker` 只负责执行隐私策略；"任务需要哪些上下文"由单独的选择步骤决定。
- **没批准就不发送**：只要有待批准的上下文，`delegate()` 就不会调用外部 Agent。
- **只监听本机**：核心默认绑定 `127.0.0.1`。
- **Rust 层负责本地敏感能力**：拉起 Python 核心、系统钥匙串、通讯加密。

## 路线图

- [x] 记忆持久化：本地 SQLite，字段级 AES-256-GCM 加密
- [x] 审计日志持久化，哈希链防篡改（`GET /v1/audit/verify`）
- [x] 上下文网关：审批流程、相关性挑选、自动脱敏
- [x] Matrix 通讯（`MatrixTransport`），用 Synapse 做集成测试（`scripts/dev-synapse.sh`）
- [ ] 端到端加密（在 Rust 层用 vodozemac）
- [x] ACP 客户端：权限请求默认拒绝，文件读写限制在会话目录内
- [ ] 与 Claude Code、Codex 端到端联调
- [x] 桌面端自动拉起核心，数据密钥存在系统钥匙串
- [x] 由 OpenAPI 生成 TypeScript 客户端（`scripts/gen-api.sh`，CI 检查）
- [x] 核心用 PyInstaller 打包为桌面端 sidecar（`scripts/build-core-sidecar.sh`、`Desktop bundle` 工作流）
- [x] 桌面端界面原型（示例数据）
