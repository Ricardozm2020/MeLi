import pytest

from meli.context import (
    ContextBroker,
    ContextItem,
    Recipient,
    Sensitivity,
    redact,
    select_relevant,
)


def test_redacts_credentials_and_contacts():
    text = (
        "deploy with sk-proj-abcdefghijklmnop1234 and ghp_" + "a" * 36 + ", "
        "mail ricardo@example.com or call +86 13812345678, password: hunter2!x"
    )
    clean, found = redact(text)
    kinds = {r.kind for r in found}
    assert {"API_KEY", "EMAIL", "PHONE", "SECRET_ASSIGNMENT"} <= kinds
    for leaked in ("sk-proj", "ghp_", "example.com", "13812345678", "hunter2"):
        assert leaked not in clean


def test_redaction_leaves_ordinary_text_alone():
    text = "Uses FastAPI 0.115 and Python 3.13; meeting at 10:30 in room 4."
    assert redact(text) == (text, [])


@pytest.mark.parametrize(
    "card",
    [
        "4111 1111 1111 1111 12",
        "card 4111-1111-1111-1111 123 ok",
        "4111111111111111 99",
        pytest.param(
            "378282246310005 7",
            marks=pytest.mark.xfail(strict=True, reason="15-digit Amex is not recognised yet"),
        ),
    ],
)
def test_card_next_to_other_digits_is_still_redacted(card):
    # A valid card followed by more digits must not be swallowed into one
    # longer non-card number and slip through (seen in 5 of 9 attempts at a
    # Luhn-based rewrite).
    clean, found = redact(card)
    assert "CARD_NUMBER" in {r.kind for r in found}
    assert not any(g in clean for g in ("4111", "3782"))


def test_private_key_block_is_removed():
    key = "-----BEGIN OPENSSH PRIVATE KEY-----\nabc\ndef\n-----END OPENSSH PRIVATE KEY-----"
    clean, found = redact(f"my key:\n{key}\nthanks")
    assert "abc" not in clean and found[0].kind == "PRIVATE_KEY"


def test_broker_redacts_shared_items_and_notes_it():
    item = ContextItem(
        id="x", content="token = abcdef123456 for CI", sensitivity=Sensitivity.PUBLIC
    )
    pkg = ContextBroker().prepare("fix CI", Recipient(name="codex"), [item])
    assert "abcdef123456" not in pkg.shared[0].content
    assert pkg.redactions[0].item_id == "x"
    assert item.content == "token = abcdef123456 for CI"  # the original is untouched


def test_denied_items_are_withheld():
    item = ContextItem(id="s", content="salary", sensitivity=Sensitivity.SENSITIVE)
    pkg = ContextBroker().prepare("t", Recipient(name="x"), [item], denied_ids={"s"})
    assert [i.id for i in pkg.withheld] == ["s"] and not pkg.pending_approval


def _item(i, content, tags=()):
    return ContextItem(id=i, content=content, tags=set(tags))


def test_relevance_picks_related_items_only():
    items = [
        _item("py", "Prefers Python and FastAPI for backend work"),
        _item("cat", "Has a cat named Mochi"),
        _item("ci", "Runs pytest before every commit", tags={"testing"}),
    ]
    picked = [i.id for i in select_relevant("Write a FastAPI endpoint with pytest tests", items)]
    assert picked[:2] == ["py", "ci"] or picked[:2] == ["ci", "py"]
    assert "cat" not in picked


def test_relevance_handles_chinese_and_pins():
    items = [_item("a", "喜欢用 FastAPI 写后端"), _item("b", "周末去爬山")]
    assert [i.id for i in select_relevant("帮我写一个后端接口", items)] == ["a"]
    assert [i.id for i in select_relevant("帮我写一个后端接口", items, pinned={"b"})][0] == "b"


def test_relevance_respects_limit():
    items = [_item(str(n), f"python note {n}") for n in range(5)]
    assert len(select_relevant("python", items, limit=2)) == 2
