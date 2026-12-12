# MeLi

[简体中文](README.zh-CN.md) · [Walkthrough and results](docs/evaluation.md) · [Architecture](docs/runtime.md)

MeLi follows personal commitments across coding sessions. Suppose an interview moves up while a reviewer asks about an old patch. MeLi can put the interview first, keep the review on your list and show why yesterday's test no longer proves anything about today's code. You choose whether to verify the new version, request an independent check or stop.

**Source preview for macOS.** The core and bilingual task panel run locally. There are no model calls. The two offline Python roles use narrow syntax rules. Public replies stay drafts.

## Try it

Install uv, Python 3.11 or newer, Node 22 and pnpm 10. The first dependency install needs a connection. In one terminal, from the repository root, run the synthetic replay and start the core.

```sh
cd core
uv sync --locked
uv run python -m meli.personal.demo
uv run meli
```

In another terminal, from the repository root, start the panel.

```sh
cd apps/desktop
pnpm install --frozen-lockfile
pnpm dev
```

Open http://localhost:1420. The core listens on 127.0.0.1 port 8766. For a native window, install Rust and the macOS development tools and run `pnpm tauri dev` in place of the dev server. The native launcher reuses a running core. Stop a manually launched core in its terminal.

For the **real local walkthrough** on macOS, install Chrome, free ports 1420 and 8766 and run from the repository root. It builds a Python wheel, installs it into a temporary environment and exercises the production panel twice. No model key, GitHub account or personal database is needed.

```sh
(cd apps/desktop && pnpm install --frozen-lockfile && pnpm build)
bash scripts/check-fresh.sh
```

## What to expect

| Choice | Behavior |
| --- | --- |
| Create two commitments | Compare due dates, available time and priority. A waiting commitment stays on the board. |
| Review without files | A labeled simulator records the handoff. It produces no proof. |
| Select Python files | Inspect the file list, digest and action. Approve a patch suggestion, blind review or fixed unittest run separately. Only the selected snapshot is tested. |
| Correct a suggestion | Keep the change on this task or confirm a rule for goals with the same title. A rule can suggest a review. It cannot approve one. |
| Enable background follow-up | While the core runs it checks due times and selected event directories. Public PR monitoring requires a saved target. Closing the native app keeps its core alive while enabled. |
| Enter a public PR | Anonymous, audited reads of the PR and reviews. A closed PR or dismissed latest review stops the commitment. No replies are published. |

## Data and version boundary

The workspace starts empty in ~/.meli-personal. The encrypted SQLite database and its local key are separate files in that directory. The previous room prototype at commit 664e8a5 has different clients, API, keys and data. There is no migration. The personal runtime leaves ~/.meli untouched.

Use a trusted single-user machine and trusted sample projects. See [security limits](SECURITY.md), [runtime and event format](docs/runtime.md) and [how to contribute a counterexample](CONTRIBUTING.md). Signed installers and Windows support are outside this preview.
