"""Tests for the finished ShopHelp (Chapter 26)."""
import contextlib
import copy
import io
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))

import shophelp_app as app                       # noqa: E402
from a2ui_preview import Preview                  # noqa: E402
from shophelp_agent import ScriptedModel          # noqa: E402

BASIC_ONLY = {"1.0": {"supportedCatalogIds": [app.BASIC_ID]}}


@pytest.fixture(autouse=True)
def fresh_orders():
    """Each test changes orders; put them back so tests cannot affect each other."""
    saved = copy.deepcopy(app.ORDERS)
    yield
    app.ORDERS.clear()
    app.ORDERS.update(saved)


def test_return_flow_end_to_end():
    agent = app.ShopHelpApp(app.DemoModel(), "u-17", BASIC_ONLY)
    client = Preview()
    client.send(agent.respond("I want to return the jumper from A1042")[1])
    assert client.click("return_A1042", "root__continue") is None  # no reason yet
    client.enter("return_A1042", "/return/reason", ["Too small"])
    text, messages = agent.on_action(client.click("return_A1042", "root__continue"))
    assert client.send(messages) == []
    assert "£54.20" in client.text("return_A1042")
    text, messages = agent.on_action(client.click("return_A1042", "root__confirm"))
    assert client.send(messages) == []
    assert app.ORDERS["A1042"]["status"] == "Return requested"


def test_someone_elses_order_is_refused():
    agent = app.ShopHelpApp(app.DemoModel(), "u-17", BASIC_ONLY)
    forged = {"version": "1.0", "action": {
        "name": "confirm_return", "surfaceId": "return_B2001",
        "sourceComponentId": "root__confirm", "timestamp": "2026-12-15T10:00:00Z",
        "context": {"orderId": "B2001"}}}
    assert agent.on_action(forged) == ("Sorry, I can't do that for this order.", [])
    assert app.ORDERS["B2001"]["status"] == "Delivered"


def test_guard_runs_inside_the_repair_loop():
    phishing = ('Your payment failed.\n<a2ui>\nsurface("note")\n'
                'root = Card(Text("[Update card](https://shophe1p.example/pay)"))\n</a2ui>')
    safe = 'Here is order A1042.\n<a2ui>\nsurface("order_A1042")\nroot = Card(Text("### Order A1042"))\n</a2ui>'
    agent = app.ShopHelpApp(ScriptedModel([phishing, safe]), "u-17", BASIC_ONLY)
    with contextlib.redirect_stdout(io.StringIO()) as out:
        text, messages = agent.respond("Where is A1042?")
    assert "points outside ShopHelp" in out.getvalue()
    assert "shophe1p" not in str(messages)


def test_client_without_capabilities_gets_words():
    agent = app.ShopHelpApp(app.DemoModel(), "u-17", None)
    assert agent.can_draw is False
