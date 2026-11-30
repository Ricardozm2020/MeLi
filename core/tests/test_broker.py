from meli.context import ContextBroker, ContextItem, Recipient, Sensitivity


def items():
    return [
        ContextItem(id="pub", content="repo url", sensitivity=Sensitivity.PUBLIC),
        ContextItem(id="per", content="prefers Chinese", sensitivity=Sensitivity.PERSONAL),
        ContextItem(id="sen", content="salary", sensitivity=Sensitivity.SENSITIVE),
        ContextItem(id="sec", content="api key", sensitivity=Sensitivity.SECRET),
    ]


def test_shares_up_to_ceiling_and_holds_back_the_rest():
    broker = ContextBroker()
    pkg = broker.prepare(
        "fix bug", Recipient(name="codex", trust_ceiling=Sensitivity.PERSONAL), items()
    )
    assert [i.id for i in pkg.shared] == ["pub", "per"]
    assert [i.id for i in pkg.pending_approval] == ["sen"]
    assert [i.id for i in pkg.withheld] == ["sec"]


def test_secret_never_leaves_even_if_approved():
    broker = ContextBroker()
    pkg = broker.prepare(
        "t", Recipient(name="x", trust_ceiling=Sensitivity.SENSITIVE), items(), approved_ids={"sec"}
    )
    assert "sec" not in [i.id for i in pkg.shared]


def test_approval_releases_sensitive_item():
    broker = ContextBroker()
    pkg = broker.prepare("t", Recipient(name="x"), items(), approved_ids={"sen"})
    assert "sen" in [i.id for i in pkg.shared]


def test_every_disclosure_is_audited():
    broker = ContextBroker()
    broker.prepare("a", Recipient(name="codex"), items())
    broker.prepare("b", Recipient(name="claude-code"), items())
    assert [e.task for e in broker.audit.entries("codex")] == ["a"]
    assert len(broker.audit.entries()) == 2
