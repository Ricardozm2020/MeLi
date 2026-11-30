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
   ├── delegation/   把任务委派给外部 Agent（计划用 ACP 对接 Claude Code、Codex）
   └── messaging/    统一消息模型 + Transport 抽象（Matrix 为第一个实现）
```

## 关键设计

- **核心不直接依赖 nanobot**：通过 `runtime/` 适配，方便跟进上游，也便于以后替换或增加运行时。
- **策略与相关性分离**：`ContextBroker` 只负责执行隐私策略；"任务需要哪些上下文"由单独的选择步骤决定。
- **没批准就不发送**：只要有待批准的上下文，`delegate()` 就不会调用外部 Agent。
- **只监听本机**：核心默认绑定 `127.0.0.1`。
- **Rust 层负责本地敏感能力**：拉起 Python 核心、系统钥匙串、通讯加密。

## 路线图

- [ ] 记忆持久化：本地 SQLite，静态加密
- [ ] 审计日志持久化与桌面端浏览界面
- [ ] Matrix Transport（端到端加密）
- [ ] ACP 委派：Claude Code、Codex
- [ ] 桌面端拉起 Python 核心（sidecar）
- [ ] 由 OpenAPI 生成 TypeScript 客户端
- [x] 桌面端界面原型（示例数据）
