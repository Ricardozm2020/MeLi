# MeLi

[English](README.md) · 本地个人助手预览

把一件事交给 MeLi 持续跟进。回来时查看发生了什么变化、哪些结论仍有依据，再决定继续、暂停或撤回。中英文任务面板连接本地 Python 服务。当前复核使用模拟执行器，不会代发消息。

从仓库根目录运行无密钥演示，再启动核心。

```sh
cd core
uv sync --locked
uv run python -m meli.personal.demo
uv run meli
```

另开终端，从仓库根目录启动桌面界面。

```sh
cd apps/desktop
pnpm install --frozen-lockfile
pnpm dev
```

打开 http://localhost:1420。核心只监听本机 8766 端口。新版在 ~/.meli-personal 独立建库，不读取聊天原型的配置、密钥、数据和审批，旧客户端不适用。参阅[安全边界](SECURITY.md)和[贡献指南](docs/zh-CN/CONTRIBUTING.md)。
