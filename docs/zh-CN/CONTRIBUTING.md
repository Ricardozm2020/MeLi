# 参与贡献

[English](../../CONTRIBUTING.md) · [验收记录](../evaluation.md) · [架构](../runtime.md)

可以从一组反例开始。在[契约测试](../../core/tests/test_personal_contract.py)中固定初始目标、时间和证据，只改一个条件。断言下一步、真正派发的次数、可见材料和最终状态。涉及重启时，用临时库和真实子进程验证。只用合成样本。

也可以独立提交一个离线执行器。先说明允许的输入、动作、输出和停止条件。参考[离线角色](../../core/src/meli/personal/assistants.py)，将预览、网关复核、实际派发和回执分开。验证成功、失败、环境不可用、撤回和版本变化。新增出站路径需要先确认隐私边界，修改上下文策略须附带测试。

从仓库根目录运行以下检查。仅当接口类型变化时执行第一条。

```sh
bash scripts/gen-api.sh
(cd core && uv run ruff check . && uv run ruff format --check . && uv run pytest)
(cd apps/desktop && pnpm install --frozen-lockfile && pnpm build)
python3 scripts/check-doc-refs.py
(cd apps/desktop/src-tauri && cargo check --locked)
```

修改生命周期时，在 core 目录运行 `uv run python ../scripts/check-background.py`，确保可以调用 Rust。端到端验收在装有 Chrome 的 macOS 上从仓库根目录执行 `bash scripts/check-fresh.sh`。每个 PR 说明动机、设计、验证依据与限制，区分真实执行与模拟结果。
