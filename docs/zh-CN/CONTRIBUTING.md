# 参与贡献

[English](../../CONTRIBUTING.md)

项目处于早期阶段，欢迎通过 Issue 讨论想法。

- 提交前请运行：`cd core && uv run ruff check . && uv run ruff format --check . && uv run pytest`
- 桌面端：`cd apps/desktop && pnpm build`
- 一个 PR 只做一件事，并说明动机和验证方式
- 涉及隐私策略（`core/src/meli/context/`）的改动必须附带测试
- README 配图的源文件在 `docs/design/`（横幅、全局架构图、上下文网关图）和 `apps/desktop/`（界面截图，`?lang=en|zh`），改动后请重新生成中英文、亮色暗色四个版本
