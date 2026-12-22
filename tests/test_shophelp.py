"""ShopHelp's test suite (Chapter 25). Run with: pytest -q tests"""
import contextlib
import io
import json
import os
import pathlib
import sys

import pytest

HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE.parent))

from a2ui_checks import unresolved_paths            # noqa: E402
from a2ui_preview import Preview                    # noqa: E402
from shophelp_agent import ScriptedModel, ShopHelpAgent   # noqa: E402
from shophelp_guard import check_outgoing           # noqa: E402
from shophelp_macros import make_macro_processor    # noqa: E402
from turn_log import REJECTED                       # noqa: E402

CARD = '''Here it is.
<a2ui>
surface("order_A1042")
$/order = {id: "A1042", status: "Shipped"}
root = Card(Column([Text($/order/id), Text($/order/status)]))
</a2ui>'''


def quiet(call, *args):
    with contextlib.redirect_stdout(io.StringIO()):
        return call(*args)


# 1. Snapshot: the macro's output must not change by accident.
def test_order_card_macro_snapshot():
    processor, expander = make_macro_processor()
    reply = ('Here it is.\n<a2ui>\nsurface("order_A1042")\n'
             'root = OrderCard("A1042", Event("track_order", {orderId: "A1042"}))\n</a2ui>')
    agent = ShopHelpAgent(ScriptedModel([reply]), processor, expander)
    _, messages = agent.respond("Where is A1042?")
    snapshot = HERE / "snapshots" / "order_card.json"
    if os.environ.get("UPDATE_SNAPSHOTS") or not snapshot.exists():
        snapshot.write_text(json.dumps(messages, indent=1))
    assert messages == json.loads(snapshot.read_text())


# 2. Every absolute path in our canned surfaces points at data.
@pytest.mark.parametrize("name", ["shophelp-web/src/canned_order.json",
                                  "shophelp_flutter/test/canned.json"])
def test_canned_paths_resolve(name):
    messages = json.loads((HERE.parent / name).read_text())
    assert unresolved_paths(messages) == []


def test_path_typo_is_caught():
    bad = CARD.replace("$/order/status", "$/order/staus")
    _, messages = ShopHelpAgent(ScriptedModel([bad])).respond("Where is A1042?")
    assert unresolved_paths(messages) == [
        "order_A1042 root_child_children_1 -> /order/staus"]


# 3. Every failure we have seen in production stays fixed.
@pytest.mark.parametrize("path", sorted((HERE / "regressions").glob("*.json")),
                         ids=lambda p: p.stem)
def test_regression(path):
    case = json.loads(path.read_text())
    agent = ShopHelpAgent(ScriptedModel([case["bad"], case["good"]]))
    text, messages = quiet(agent.respond, case["ask"])
    assert messages, "the repair loop should recover"
    assert sum(t["text"].startswith(REJECTED) for t in agent.history) == 1


# 4. The agent recovers when the client has lost a surface.
def test_recovers_from_lost_surface():
    update = 'Delivered!\n<a2ui>\nsurface("order_A1042")\n$/order/status = "Delivered"\n</a2ui>'
    agent = ShopHelpAgent(ScriptedModel([CARD, update, CARD]))
    agent.respond("Where is A1042?")
    client = Preview()                        # the app was restarted
    _, messages = agent.respond("Has it arrived?")
    errors = quiet(client.send, messages)
    assert errors[0]["error"]["code"] == "INTEGRITY_ERROR"
    _, messages = agent.on_error(errors[0])
    assert "createSurface" in messages[0]
    assert quiet(client.send, messages) == []


# 5. The security guard still blocks the attack from Chapter 23.
def test_guard_blocks_phishing():
    import guard_demo
    assert len(check_outgoing(guard_demo.poisoned)) == 2
    # Tricky addresses: each must be caught, the genuine ones must pass.
    text = lambda t: [{"version": "1.0", "updateComponents": {"surfaceId": "s",
        "components": [{"id": "t", "component": "Text", "text": t}]}}]
    tricky = ["[x](https://evil.example\\@shophelp.example/a)",   # backslash
              "[x](https://me@evil.example/a)",                     # user info
              "[x][1]\n\n[1]: https://evil.example/a",               # reference link
              "<https://evil.example/a>",                           # autolink
              "[x]( https://evil.example/a)",                       # leading space
              "![pixel](https://evil.example/p.png)"]                # tracking image
    for t in tricky:
        assert check_outgoing(text(t)), t
    assert check_outgoing(text("[Track](https://shophelp.example/t/A1042)")) == []
    # ...and refuses actions with a missing, extra or foreign orderId.
    from shophelp_guard import authorize_action
    orders = {"A1042": {"owner": "u-17"}, "B2001": {"owner": "u-99"}}
    ask = lambda ctx: authorize_action("u-17", {"name": "cancel_order", "context": ctx}, orders)
    assert ask({"orderId": "A1042"}) is None
    assert ask({}) and ask({"orderId": "B2001"}) and ask({"orderId": ["A1042"]})
