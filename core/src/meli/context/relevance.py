import re
from collections.abc import Iterable

from meli.context.sensitivity import ContextItem

_WORD = re.compile(r"[a-z0-9]+")
_CJK = re.compile(r"[一-鿿]+")
_STOP = {"the", "a", "an", "to", "of", "and", "or", "for", "in", "on", "with", "my", "me", "it"}


def _tokens(text: str) -> set[str]:
    """Words for Latin text, character bigrams for CJK text."""
    lower = text.lower()
    tokens = {w for w in _WORD.findall(lower) if w not in _STOP and len(w) > 1}
    for run in _CJK.findall(text):
        tokens.update(run[i : i + 2] for i in range(len(run) - 1))
        if len(run) == 1:
            tokens.add(run)
    return tokens


def score(task: str, item: ContextItem) -> float:
    task_tokens = _tokens(task)
    if not task_tokens:
        return 0.0
    item_tokens = _tokens(item.content) | {t.lower() for t in item.tags}
    overlap = len(task_tokens & item_tokens)
    tag_hits = sum(1 for t in item.tags if t.lower() in task.lower())
    return overlap / len(task_tokens) + tag_hits


def select_relevant(
    task: str,
    items: Iterable[ContextItem],
    limit: int = 10,
    pinned: set[str] | None = None,
) -> list[ContextItem]:
    """Pick the items a task most likely needs.

    Deliberately simple and explainable: token overlap plus tag matches.
    ``pinned`` ids (chosen by the user) are always included. Items that share
    nothing with the task are left out, which is the privacy-preserving
    default; an embedding-based scorer can replace ``score`` later.
    """
    pinned = pinned or set()
    items = list(items)
    chosen = [i for i in items if i.id in pinned]
    rest = [(score(task, i), i) for i in items if i.id not in pinned]
    rest = [(s, i) for s, i in rest if s > 0]
    rest.sort(key=lambda p: p[0], reverse=True)
    return chosen + [i for _, i in rest[: max(0, limit - len(chosen))]]
