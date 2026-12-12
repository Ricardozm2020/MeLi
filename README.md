<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/banner-dark.png">
  <img src="docs/images/banner-light.png" alt="MeLi · A personal agent for follow-through. Revision A passed. Should we check B?" width="100%">
</picture>

<div align="center">
  <p>
    <strong>English</strong> · <a href="README.zh-CN.md">简体中文</a>
  </p>
  <p>
    <a href="https://github.com/Ricardozm2020/MeLi/actions/workflows/ci.yml"><img src="https://github.com/Ricardozm2020/MeLi/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI"></a>
    <a href="LICENSE"><img src="https://img.shields.io/badge/license-Apache--2.0-blue" alt="Apache-2.0"></a>
    <img src="https://img.shields.io/badge/python-%3E%3D3.11-3776AB?logo=python&logoColor=white" alt="Python 3.11+">
    <img src="https://img.shields.io/badge/desktop-Tauri%202-24C8DB?logo=tauri&logoColor=white" alt="Tauri 2">
    <img src="https://img.shields.io/badge/status-early%20preview-orange" alt="Early preview">
  </p>
  <p><a href="#quick-start">Quick start</a> · <a href="docs/design/README.md">Design</a> · <a href="docs/evaluation.md">Demo &amp; evaluation</a> · <a href="CONTRIBUTING.md">Contribute</a></p>
</div>

# MeLi

**MeLi is an open-source, local-first personal agent for developers.** Give it something to follow up on. When you return to a different session, a different assistant or a changed codebase, you can still see the original goal, the evidence that holds up and the next decision that needs you.

> [!NOTE]
> This macOS source preview uses local rules and needs no model key. Select Python files for offline analysis and isolated tests. Handoffs without files use a simulator. Public replies stay local drafts.

## You have 30 minutes tonight

You promised a maintainer you would check a reminder bug. While you’re away, the code changes, the same review arrives twice and tomorrow’s interview moves up.

| What changed | What you see when you return |
| --- | --- |
| You raise the priority of interview prep | Prepare interview examples first. The promise to the maintainer stays on your list. |
| A duplicate review arrives and revision B replaces A | The same event counts once. The passing test for A stays in history. B needs a fresh check. |
| You ask for an independent review | Inspect the handoff before approval. It excludes the previous verdict and your interview notes. |
| The request is withdrawn | Unsent work stops. A late receipt stays in history without reopening the task. |

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/app-dark.png">
  <img src="docs/images/app-light.png" alt="Interview preparation ranks first. The selected reminder task shows a review proposal, the file digest and the approval controls." width="100%">
</picture>

*Production panel with synthetic data. Compare the private note with the list of fields in the handoff below it.*

## Quick start

Install [uv](https://docs.astral.sh/uv/) and Python 3.11 or newer. Replay both outcomes in a temporary workspace without a GitHub account or model key.

```bash
git clone https://github.com/Ricardozm2020/MeLi.git
cd MeLi/core
uv sync --locked
uv run python -m meli.personal.demo
```

Look for `old_result_expired` set to true. The first run ends in `draft` and the second in `withdrawn`. The replay supplies synthetic test evidence.

<details>
<summary><strong>Open the bilingual task panel</strong></summary>

Start the core from the same core directory.

```bash
uv run meli
```

In another terminal, from the repository root, use Node.js 22 and pnpm 10.

```bash
cd apps/desktop
pnpm install --frozen-lockfile
pnpm dev
```

Open http://localhost:1420. The core listens on 127.0.0.1 port 8766. For a native window, install [Rust and the Tauri prerequisites](https://tauri.app/start/prerequisites/) and replace the last command with `pnpm tauri dev`. Stop a manually launched core in its terminal.

</details>

<details>
<summary><strong>Run both outcomes with real tests</strong></summary>

On macOS, use a standalone Python interpreter, install Chrome and free ports 1420 and 8766. Run from the repository root.

```bash
(cd apps/desktop && pnpm install --frozen-lockfile && pnpm build)
bash scripts/check-fresh.sh
```

This builds and installs the wheel, starts the core in a temporary workspace and exercises the production panel in Chrome. It checks receipts against the CLI and audit history. See the [90-second walkthrough, results and failure review](docs/evaluation.md).

</details>

## Who gets what?

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/context-gateway-dark.png">
  <img src="docs/images/context-gateway-light.png" alt="The owner previews the review scope. A new revision expires the proposal. The offline reviewer analyzes only selected files." width="100%">
</picture>

| Action | Scope |
| --- | --- |
| Continue work | The proposal can include an approved prior assessment. The offline tool suggests a diff for simple Python comparisons with None. It leaves the files unchanged. |
| Independent review | The proposal excludes prior judgments. A separate pass over selected files distinguishes additional findings from repeated ones. |
| Verify | Approve the fixed unittest command separately. The receipt records the snapshot digest, environment, exit status and output. |
| Prepare a public draft | Use the shareable objective, current revision and verified summary. You decide whether to send it. |

A correction can stay on one task. Confirm a review-first preference to reuse it for goals with the same title. Each action still requires its own approval.

## Architecture

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/architecture-dark.png">
  <img src="docs/images/architecture-light.png" alt="Desktop and CLI share one local core connected to encrypted storage, sandboxed execution and optional read-only GitHub monitoring." width="100%">
</picture>

- **Background follow-up is opt-in.** The running core checks deadlines and a selected event directory. It can stay alive after the native window closes. It cannot run while the computer is off.
- **GitHub monitoring needs a public PR you select.** The gateway allows anonymous reads of that PR and its reviews. The workspace checks at most one target every 15 minutes automatically. Manual refresh is available. Closure or dismissal of the latest review ends the commitment.
- **Data stays in ~/.meli-personal.** The database is encrypted and the key is in the same directory. Use a trusted single-user machine and trusted samples. The preview starts empty, leaves ~/.meli untouched and does not support the old room clients.

[Design decisions](docs/design/README.md) · [Event format and recovery](docs/runtime.md) · [Security boundaries](SECURITY.md)

## Progress and open questions

- [x] Restart recovery, priority ranking, scoped handoffs, isolated execution and background checks
- [x] Twelve paired scenarios and two end-to-end outcomes from a fresh install
- [x] Observed [PR #18](https://github.com/Ricardozm2020/MeLi/pull/18) go from open to closed and cancel a pending review
- [ ] Observe a real review dismissal and a physical sleep/wake cycle
- [ ] Compare manual recall, written handoffs and MeLi across at least five real resumptions over two weeks

There are no external model calls, cross-provider integrations or signed installers in this preview. [Changelog](CHANGELOG.md)

## Contribute

Bring a [case where MeLi gets the decision wrong](https://github.com/Ricardozm2020/MeLi/issues). For example, what should the panel show when an assistant claims a fix but the current version has no test evidence? Use fictional data and leave personal records out of reports.

| Start here | What to try |
| --- | --- |
| [Acceptance fixtures](core/tests/test_personal_contract.py) | Add a pair of cases that differ by one condition |
| [Core runtime](core/src/meli/personal) | Improve a decision rule, recovery behavior or offline executor |
| [Desktop](apps/desktop) | Improve the handoff preview or how evidence is presented |
| [Design and artwork](docs/design) | Reproduce screenshots or update bilingual diagrams |

Read the [contribution guide](CONTRIBUTING.md) before opening a PR. Report security issues privately under the [security policy](SECURITY.md).

## Credits and license

Thanks to the [FastAPI](https://github.com/fastapi/fastapi), [React](https://github.com/facebook/react), [Tauri](https://github.com/tauri-apps/tauri) and [Playwright](https://github.com/microsoft/playwright) communities for the tools behind the app and its tests.

[Apache-2.0](LICENSE)
