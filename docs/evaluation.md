# Reproduce the evening scenario

[Setup](../README.md) · [中文安装说明](../README.zh-CN.md) · [Runtime](runtime.md)

## Ninety-second walkthrough

Prepare dependencies and build the panel first. Use the commands from the repository root.

| Time | What to show |
| --- | --- |
| 0–15 s | Run the synthetic replay below. The open-source task starts first. The interview moves up. A duplicate review creates no second job. |
| 15–30 s | Compare the old result and the new revision. The old result is historical. The independent reviewer sees the acceptance criterion without the prior opinion or interview notes. |
| 30–55 s | Run the fresh installation check. It uses a temporary home, a built wheel, Chrome and the real macOS executor. Point out the two separate core lifetimes. |
| 55–75 s | In the continuing branch the reviewer analyzes a snapshot. A separate unittest run verifies the new version. Only that version appears in the public draft. |
| 75–90 s | In the withdrawal branch the audit stops at preview for the pending review. No review job starts. The earlier test remains in history and the interview stays active. |

```sh
(cd core && uv run python -m meli.personal.demo)
(cd core && uv run pytest -q tests/test_personal_contract.py -k test_e)
bash scripts/check-fresh.sh
```

The fast [synthetic replay](../core/src/meli/personal/demo.py) deliberately injects simulated evidence. The [fresh install check](../scripts/check-desktop.py) generates its Python sample and events locally and requires real passing receipts. The latter runs headlessly. To inspect receipts interactively, start the panel, select a Python file containing the following code, choose Verify and approve the displayed snapshot.

```python
import unittest

class Reminder(unittest.TestCase):
    def test_rescheduled(self):
        self.assertEqual([t for t in (1, 2) if t == 2], [2])
```

Save it as test_alarm.py. Change the expected value to [1] and load it again. The previous proof expires and the new run fails. The panel shows the assertion in the receipt. No draft should be available.

## Results on macOS, 2026-12-12

| Experiment | Observation |
| --- | --- |
| Paired decisions | 12 groups passed, 14 parameterized cases. The full local Python suite passed 86 tests. |
| Fresh wheel and desktop | Both outcomes passed. The CLI, browser and audit agree on the review run. The simulated old database and key retained their bytes and modification times. |
| Offline collaboration | One new finding and one repeated finding in the mutable-default fixture. The diff left input files intact. Wall time is recorded in each receipt. The two rule-based passes incurred no API fees. |
| Real anonymous GitHub read | MeLi PR 16 returned closed and an empty review list. Two GET attempts were audited. Mock transport covered review dismissal, stale replies, duplicate checks and disconnection. |
| Background operation | A real Rust lifecycle adapter detached and reconnected to the same Python process. A synthetic clock covered wake-up. Physical sleep and a signed native installer were not tested. |
| Model providers | Zero requests. Semantic quality and provider cost comparisons were not measured. |

### Where to find each counterexample

[Contract tests](../core/tests/test_personal_contract.py) contain E01 through E12. Use the ID with pytest's -k option to run a pair.

| Pair | Difference to inspect | Integration evidence |
| --- | --- | --- |
| E01 | Changed priority reorders work without discarding it | [Agenda](../core/tests/test_personal_decisions.py) |
| E02, E04 | Withdrawal stops pending work. Duplicate observations do not schedule work twice. | [Directory](../core/tests/test_monitor.py) and [GitHub](../core/tests/test_github.py) |
| E03, E09 | Current-version proof differs from stale evidence and unsupported claims | [Real isolation](../core/tests/test_personal_sandbox.py) |
| E05, E08 | A changed recipient loses authorization. Interrupted work resumes only before dispatch. | [Process interruption](../core/tests/test_personal_runtime.py) |
| E06, E07 | Owner, implementer, independent reviewer and public view have different material | [Projections](../core/tests/test_personal_decisions.py) |
| E10, E11 | Confirmed advice stays in scope. An unchanged conflict does not trigger a second reminder. | [Corrections and comparisons](../core/tests/test_personal_sandbox.py) |
| E12 | Late results leave withdrawn work closed | [Receipt after cancellation](../core/tests/test_personal_runtime.py) |

## Failure review

A crash immediately after approval left a ready action. Renaming the goal before restart still let that action run. The recipient and code version matched, so the original checks missed the change in purpose. The failing test recorded a returned receipt where it expected expiration.

The service now expires pending and ready proposals in the same transaction as the goal rename. A paired test changes only priority and verifies that the same run still resumes exactly once. Reproduce with the command below.

```sh
(cd core && uv run pytest -q tests/test_personal_runtime.py -k recovery_rechecks_goal)
```

## What remains a product question

For two weeks record at least five real resumptions. For each method log time spent leaving notes, recovering context, correcting the recommendation and approving the first correct action. Add those seconds per episode. Compare MeLi with the faster of manual reconstruction and a written handoff. Keep the raw observations and report the median percentage saving. A 30% reduction is a proposed signal to continue development. The automated examples provide no evidence of that saving.

| Episode | Manual total (s) | Handoff total (s) | MeLi note + resume + correct + approve (s) | First correct action | Privacy, stale evidence or duplicate issue |
| --- | --- | --- | --- | --- | --- |
| Enter a real case | | | | | |
