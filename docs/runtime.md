# How a commitment runs

[Design decisions](design/README.md) · [Try the two outcomes](evaluation.md) · [Security boundaries](../SECURITY.md)

```mermaid
flowchart TD
  UI[Desktop panel] --> API[FastAPI on loopback]
  CLI[CLI] -->|core running| IPC[Private Unix socket]
  CLI -->|offline| S
  API --> S[Local application service]
  IPC --> S
  F[Clock and selected event files] --> M[Monitor]
  M -->|approved public target| G[ContextBroker and audit]
  G -->|anonymous GET| GH[GitHub PR and reviews]
  GH -->|status and head| M
  M -->|observations| D[Commitment and ranking rules]
  S --> D
  D <--> DB[(Encrypted workspace and journal)]
  D -->|preview| U[Owner decision]
  U --> S
  S -->|approved payload| G
  G -->|versioned snapshot| X[macOS restricted Python]
  X -->|artifact and exit status| S
  D -->|current verification| P[Local draft]
```

## Decisions and evidence

The [domain](../core/src/meli/personal/domain.py) uses supplied times and observations. It has no I/O. A deadline within the available window takes precedence, then work that fits, then higher priority and shorter duration. Waiting or paused tasks stay visible. A one-off correction belongs to its source commitment. Confirming the review-first option makes that preference available to tasks with the same goal title.

The [service](../core/src/meli/personal/service.py) commits a decision with its next step. It rechecks the recipient, purpose, allowed fields and revision before dispatch. Changing a goal title, replacing an assistant or changing a version invalidates outstanding work. Priority changes reorder the list. Approval is consumed by one run. An interrupted dispatch with no result becomes unknown and requires inspection. A late receipt cannot reopen a withdrawn commitment.

The CLI uses a Unix socket in a private temporary directory while the core is online. When offline it runs one command through the same service. Only the running core performs startup recovery. The [repository](../core/src/meli/personal/repository.py) writes one encrypted workspace and a separate encrypted journal in a SQLite transaction. Only row numbers are in the clear in these two tables. The data key is stored alongside the database. The design targets one local owner and small snapshots.

A file selection is a flat collection of Python source strings. SHA-256 covers the sorted filename-to-content mapping. A local snapshot digest and a Git commit are separate identities. Uploading files does not attest that they came from a tracked PR. Recheck the selection when the head changes.

| Role | Input and output |
| --- | --- |
| Continue work | The handoff can include an approved prior assessment. The offline syntax worker reads selected files and suggests a diff for simple name comparisons with None. |
| Independent review | The handoff excludes prior opinions. A separate read-only pass checks those comparisons, mutable defaults and bare exception handlers. |
| Verification | A separate fixed unittest run produces a versioned receipt. The owner can inspect case output. Verified results apply only to that snapshot. |
| Public draft | A template uses the shareable objective, revision and verification summary. No raw logs, personal goals or private notes are published. |

The static worker uses the files alone. It does not interpret natural-language instructions. A new finding can still require human judgment after tests pass. Two failures on one snapshot suggest a second look. No second assistant starts automatically. Unrestricted external agent protocols lack a controlled tool boundary in this preview, so the runtime does not load them.

## Follow-up

In the desktop panel save a directory for one commitment. Add one UTF-8 JSON file per observation. The monitor assigns the directory as the source and uses the event key to deduplicate. Timestamps and deadlines are Unix seconds.

```json
{"source":"example","key":"review-2","at":42,"kind":"review","value":"Please recheck the new time"}
```

Use revision to invalidate old evidence, waiting to wait for someone else, deadline to change the due time, and withdraw to end the commitment. Files can change task state. Choose a directory only you trust. External data cannot create an approval. When enabled, the core checks every five seconds and picks up changed files after wake. Turning background mode off stops automatic checks. A manual refresh remains available.

For GitHub save a public identifier such as Ricardozm2020/MeLi#16. Saving sources replaces the previous directory and PR settings. The only remote traffic in the app is an anonymous GET to api.github.com for the specified PR and another for up to 100 reviews. Background mode checks at most one object per 15 minutes across the workspace, rotating targets. Manual refresh can query earlier. There is no token, redirect following, repository download, model provider or write request.

The core stores the latest head, PR state, most recent submitted review ID and state, timestamps, local observations and request audit. It discards review bodies. An older response cannot reverse a newer PR state. On a connection failure or an incomplete review page the panel keeps the last checked snapshot and shows an error. A closed PR or dismissed latest review ends the tracked commitment. Reopening a PR does not restart it. This polling model cannot reconstruct changes that occurred entirely between checks.
