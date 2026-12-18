"""Tests for the Dinner Planner server: python -m pytest -q tests"""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "server"))

from demo_model import DemoModel, read_request  # noqa: E402
from planner import Session, enforce_facts, plan_facts  # noqa: E402


def run(events):
    out = {"text": "", "messages": [], "express": ""}
    for kind, value in events:
        if kind == "text":
            out["text"] += value
        elif kind == "a2ui":
            out["messages"] += value
        else:
            out[kind] = value
    return out


def kinds(messages):
    return [next(k for k in m if k != "version") for m in messages]


def test_reads_a_request():
    assert read_request("Dinners for four, Monday to Thursday, vegetarian, nothing over 40 minutes") == {
        "people": 4, "days": ["Monday", "Tuesday", "Wednesday", "Thursday"],
        "diet": "Vegetarian", "minutes": 40}
    assert read_request("vegan dinners, two of us")["people"] == 2


def test_missing_details_draw_the_setup_surface():
    reply = run(Session(DemoModel(delay=0)).say("Can you plan dinners for us?"))
    assert kinds(reply["messages"])[0] == "createSurface"
    assert reply["messages"][0]["createSurface"]["surfaceId"] == "setup"
    assert "ServingsStepper" in json.dumps(reply["messages"])


def test_a_full_request_offers_matching_recipes():
    reply = run(Session(DemoModel(delay=0)).say("Vegan dinners for two, Friday to Sunday"))
    data = [m["updateDataModel"]["value"] for m in reply["messages"] if "updateDataModel" in m]
    assert data and all(r["diet"] == "Vegan" for r in data[-1])


def test_choosing_recipes_builds_and_then_updates_the_plan():
    session = Session(DemoModel(delay=0))
    run(session.say("Dinners for four, Monday to Thursday, vegetarian"))
    first = run(session.press({"action": {"name": "choose_recipe", "surfaceId": "recipes",
                                          "context": {"id": "lemon-chickpea-stew"}}}))
    assert "createSurface" in kinds(first["messages"])
    second = run(session.press({"action": {"name": "choose_recipe", "surfaceId": "recipes",
                                           "context": {"id": "spinach-ricotta-pasta"}}}))
    assert set(kinds(second["messages"])) == {"updateDataModel"}
    paths = [m["updateDataModel"]["path"] for m in second["messages"]]
    assert paths == ["/plan/meals", "/plan/items", "/plan/perServing", "/plan/count"]


def test_the_host_corrects_recipe_facts_and_drops_invented_recipes():
    wrong = [{"version": "1.0", "updateDataModel": {"surfaceId": "recipes", "path": "/recipes", "value": [
        {"id": "lemon-chickpea-stew", "title": "Stew", "minutes": 5, "cost": 0.5},
        {"id": "unicorn-pie", "title": "Unicorn pie", "minutes": 10, "cost": 1}]}}]
    fixed = enforce_facts(wrong)[0]["updateDataModel"]["value"]
    assert fixed == [{"id": "lemon-chickpea-stew", "title": "Lemon chickpea stew",
                      "minutes": 35, "cost": 2.4}]


def test_plan_facts_add_up_shared_ingredients():
    facts = plan_facts([{"id": "lemon-chickpea-stew"}, {"id": "spinach-ricotta-pasta"}])
    spinach = [i for i in facts["items"] if i["name"] == "Spinach"]
    assert spinach == [{"name": "Spinach", "amount": 400, "unit": "g"}]
    assert facts["perServing"] == 4.5 and facts["count"] == 2
