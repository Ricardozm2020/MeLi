# Contributing to MeLi

[简体中文](docs/zh-CN/CONTRIBUTING.md) · [Runtime](docs/runtime.md) · [Evaluation](docs/evaluation.md)

Start with a counterexample. Pick one situation from [the pairs](core/tests/test_personal_contract.py), hold the initial goal, clock and evidence fixed, then vary one input. Assert the next step, actual delivery count, visible fields and final state. Use synthetic text. If the case crosses a process boundary, also exercise the [service](core/src/meli/personal/service.py) with a temporary repository.

For a new offline executor, describe its inputs, allowed actions, expected artifact and stopping conditions. Keep the proposal preview, final disclosure check, dispatch record and return receipt separate. Exercise success, failure, unavailable runtime, withdrawal and a changed version. The [existing roles](core/src/meli/personal/assistants.py) demonstrate read-only execution. Do not add external traffic without an explicit privacy decision. Include tests with every policy change.

Run from the root before opening a focused pull request.

```sh
# Regenerate only when API types change
bash scripts/gen-api.sh
(cd core && uv run ruff check . && uv run ruff format --check . && uv run pytest)
(cd apps/desktop && pnpm install --frozen-lockfile && pnpm build)
python3 scripts/check-doc-refs.py
(cd apps/desktop/src-tauri && cargo check --locked)
```

For lifecycle changes run `uv run python ../scripts/check-background.py` from core with Rust on PATH. For end-to-end changes run `bash scripts/check-fresh.sh` from the repository root on macOS with Chrome. Report what ran, what was simulated and what remains unverified. Keep credentials, personal data and local databases out of examples and logs.
