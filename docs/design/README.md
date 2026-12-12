# Designing MeLi around commitments

[简体中文](README.zh-CN.md) · [Project](../../README.md) · [Runtime reference](../runtime.md) · [Evaluation](../evaluation.md)

**What should survive when a developer closes the laptop or switches assistants?** For a review, the durable facts are who is waiting, what was promised, which revision was tested and what would end the obligation. The interview that changes tonight’s priorities belongs to the same person. Its details do not belong in the review.

This document explains the decisions behind the source preview. The [runtime reference](../runtime.md) covers the event format, process model and polling limits.

## 1. Give the person a place to return to

A developer has 30 minutes. Interview preparation takes 20 and a pending review takes 15. A list ordered by the latest message would let an old review arriving twice displace the interview. MeLi ranks active commitments using the deadline window, whether the work fits, the owner's priority and estimated minutes, in that order. This is a single recommendation. It does not promise to schedule the entire evening.

| What the owner asks | What the panel must make visible | Source of truth |
| --- | --- | --- |
| What needs me? | A proposed action, an unresolved question or work needing a check | [Agenda](../../core/src/meli/personal/decisions.py) |
| What can I quote? | A current, independently verified result and the revision it covers | [Evidence and draft rules](../../core/src/meli/personal/domain.py) |
| What can wait? | Work waiting on another party, a pause or work in progress | [Task panel](../../apps/desktop/src/App.tsx) |
| Why did this stop? | Withdrawal, completion, expiry or a declined action and its run ID | [Service and journal](../../core/src/meli/personal/service.py) |

The sidebar groups commitments by decision state. Opening a task shows the owner's goal and private note above the scope of the pending handoff. Keep this separation when changing the layout. A reader should be able to compare the two sections before clicking Approve.

## 2. Keep three histories separate

| History | Durable identity | What can change independently |
| --- | --- | --- |
| Commitment | One task ID across sessions | Goal, priority, deadline, waiting state and withdrawal |
| Evidence | Source, observation time and revision | Whether the result still applies to the current files |
| Action | One run ID and a digest of the approved proposal | Recipient, purpose, file selection or revision changes require a new decision |

A priority change can move the same task down the list. Renaming a goal invalidates pending and ready work because the preview cannot infer whether the new name preserves the original purpose. This conservative rule can cost an extra approval for a spelling change. [The paired recovery test](../../core/tests/test_personal_runtime.py) checks both cases.

An observation is identified by its source and key. Replaying the same observation cannot grant permission. A newer revision clears the selected snapshot and expires pending work. The old result stays attributable to its original version. A Git commit and the digest of selected files identify different things. The preview cannot prove the files came from a given commit.

## 3. Decide exactly once about one proposal

```mermaid
stateDiagram-v2
    [*] --> pending : Preview
    pending --> denied : Decline the action
    pending --> ready : Approve all or an allowed subset
    pending --> expired : Scope changes
    ready --> expired : Recheck fails
    pending --> cancelled : Commitment ends
    ready --> cancelled : Commitment ends
    ready --> started : Record dispatch
    started --> unknown : Restart without a receipt
    started --> returned : Record receipt
    unknown --> returned : Late receipt arrives
```

The [service](../../core/src/meli/personal/service.py) writes the decision and ready step together. It rechecks the recipient, version, digest and gateway policy before recording a start. The tool runs outside the SQLite transaction. On restart a ready step is eligible for dispatch. A started step without a receipt becomes unknown, even if the process died just before invoking the tool. That ambiguity is preferable to executing twice.

A returned action can contain a failure or an unavailable environment. A separate positive check against the approved revision is needed for verified evidence. Only the owner marks a commitment fulfilled. Ending a commitment stops pending work. It cannot recall an already running process.

## 4. Separate a useful suggestion from authority

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../images/context-gateway-dark.png">
  <img src="../images/context-gateway-light.png" alt="Review scope, approval and the isolated worker" width="100%">
</picture>

- **Personal context.** The private note and personal goal stay with the owner. The objective and acceptance criteria are shareable fields. The owner can omit optional fields. The file list, digest and command must stay together for a snapshot action.
- **Independent review.** Withholding the earlier opinion reduces anchoring. The review worker parses selected Python files without importing them. It has no way to judge a natural-language requirement. A separate unittest run can settle concrete behavior. Other differences remain a human decision.
- **Learning.** A correction has a source task and scope. Confirming a review-first preference applies it to goals with the same title. Two unrelated goals with the same name can therefore share advice. The preference never creates a grant.
- **Disclosure.** The [broker](../../core/src/meli/context/broker.py) checks projected fields and rejects snapshots with recognized sensitive patterns. It cannot recognize every secret. Review the files themselves. Raw logs remain outside the public draft.

## 5. Keep a local owner while windows come and go

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../images/architecture-dark.png">
  <img src="../images/architecture-light.png" alt="Clients, local runtime, storage and execution boundaries" width="100%">
</picture>

The native app can detach from its core. Online CLI commands use a private Unix socket so a second client cannot initiate recovery while the owner is working. A standalone command can use the same application service when the core is offline. The encrypted working set keeps transactions easy to inspect. Rewriting it favors small single-user projects over large repositories.

Background mode checks local times and a selected directory. One configured public PR at a time may also be queried anonymously. This is a sample of remote state. Events between two checks may never be observed. A disconnected monitor retains the last successful check and reports the error. See [process ownership](../../core/tests/test_api.py), [wake and replay](../../core/tests/test_monitor.py) and [connector tests](../../core/tests/test_github.py).

## 6. Test the trade-off

Compare a single analysis with an independent pass on the same files. Count new findings, repeated findings, elapsed time and unresolved questions. The current sample finds one additional issue. That sample cannot predict the value of a second reviewer on a real project. The [evaluation protocol](../evaluation.md) includes the cost of leaving notes, correcting advice and approving actions when measuring time saved.

## Reproduce the README images

The [banner](banner.html), [architecture](architecture.html), [handoff](context-gateway.html) and [app frame](app.html) use [shared styles](visual.css) and [language and theme selection](visual.js). The [renderer](../../scripts/render-docs.py) creates tasks through FastAPI in temporary directories and feeds the returned board to the production desktop bundle. The app frame changes with the README theme. The panel retains its actual colors.

With Chrome installed, run from the repository root.

```sh
(cd apps/desktop && pnpm install --frozen-lockfile && pnpm build)
(cd core && uv run --with playwright==1.61.0 python ../scripts/render-docs.py)
```

This produces four images in two languages and two themes under [docs/images](../images). Pass `--output ../.dev/preview --scale 0.75` for a small local preview. Review both languages for clipped labels and keep private data out of the fixture.
