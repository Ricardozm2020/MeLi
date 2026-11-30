from meli.context import ContextBroker, ContextItem, Recipient, Sensitivity
from meli.delegation import delegate


class FakeAgent:
    def __init__(self):
        self.recipient = Recipient(name="fake", trust_ceiling=Sensitivity.PERSONAL)
        self.received: list[ContextItem] | None = None

    async def run(self, task, context):
        self.received = context
        return "done"


async def test_nothing_is_sent_while_approval_is_pending():
    agent = FakeAgent()
    item = ContextItem(id="s", content="x", sensitivity=Sensitivity.SENSITIVE)
    result = await delegate(agent, "t", [item], ContextBroker())
    assert result.output is None and agent.received is None


async def test_sends_only_allowed_context():
    agent = FakeAgent()
    ok = ContextItem(id="ok", content="x", sensitivity=Sensitivity.PUBLIC)
    secret = ContextItem(id="k", content="y", sensitivity=Sensitivity.SECRET)
    result = await delegate(agent, "t", [ok, secret], ContextBroker())
    assert result.output == "done"
    assert [i.id for i in agent.received] == ["ok"]
