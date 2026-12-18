"""The Dinner Planner agent: prompts, catalog, recipe book and one session.

The agent turns what the user said (or pressed) into a stream of events:

    ("text", "...")          words for the chat
    ("a2ui", [messages])     A2UI messages, checked against the catalog
    ("express", "...")       the Express the model wrote, for the Wire tab

It works with any model that has one method, `stream(system_prompt, history)`,
which yields the reply a few characters at a time. `DemoModel` (demo_model.py)
writes replies with rules, so everything runs without an API key;
`GeminiModel` below calls Gemini.
"""
from __future__ import annotations

import copy
import json
import os
import pathlib

from a2ui.core import Catalog
from a2ui.inference_formats import ExpressFormatFactory
from a2ui.parser import A2uiPart, TextPart, to_message_dicts
from a2ui.processor import A2uiGenerator, CatalogConfig

ROOT = pathlib.Path(__file__).resolve().parent.parent
CATALOG_DOC = json.loads((ROOT / "catalog" / "catalog.json").read_text(encoding="utf-8"))
CATALOG = Catalog.from_json(CATALOG_DOC)
CATALOG_ID = CATALOG.catalog_id
BOOK = json.loads((ROOT / "data" / "recipes.json").read_text(encoding="utf-8"))
RECIPES = {r["id"]: r for r in BOOK["recipes"]}
SERVES = BOOK["serves"]
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

GENERATOR = A2uiGenerator([CatalogConfig(CATALOG)],
                          inference_format_factory=ExpressFormatFactory())
CAPABILITIES = {"1.0": {"supportedCatalogIds": [CATALOG_ID]}}
PROCESSOR = GENERATOR.create_processor(CAPABILITIES)


def recipe_book() -> str:
    """The recipe book as the model sees it: one line per recipe."""
    lines = [f"# Recipe book\n\nEvery recipe serves {SERVES}. Cost is per serving, "
             "in dollars.\n"]
    for r in BOOK["recipes"]:
        items = ", ".join(f"{i['amount']} {i['unit']} {i['name']}" for i in r["ingredients"])
        lines.append(f"- id {r['id']}: {r['title']}. Diet: {r['diet'] or 'Anything'}. "
                     f"{r['minutes']} minutes. Cost {r['cost']:.2f}. {r['summary']} "
                     f"Ingredients: {items}.")
    return "\n".join(lines)


def skills() -> str:
    """The generated skills (scripts/build_skills.py), or the SDK's snippet."""
    folder = ROOT / "skills" / "express-modular"
    files = sorted(folder.glob("*/SKILL.md"))
    if not files:
        return PROCESSOR.prompt_snippet
    return "\n\n".join(f.read_text(encoding="utf-8") for f in files)


def system_prompt() -> str:
    """Read on every turn, so an edit to prompts/ takes effect at once."""
    parts = [(ROOT / "prompts" / name).read_text(encoding="utf-8")
             for name in ("role.md", "flow.md")]
    return "\n\n".join(parts + [recipe_book(), skills()])


# ------------------------------------------------------------------ the host's rules
def plan_facts(meals: list) -> dict:
    """What the plan's numbers must be, worked out from the chosen recipes."""
    items: dict[tuple, dict] = {}
    base = 0.0
    for meal in meals:
        r = RECIPES.get(meal.get("id"))
        if r is None:
            continue
        base += r["cost"] * SERVES
        for i in r["ingredients"]:
            key = (i["name"], i["unit"])
            row = items.setdefault(key, {"name": i["name"], "amount": 0, "unit": i["unit"]})
            row["amount"] += i["amount"]
    return {"items": list(items.values()), "baseCost": round(base, 2), "count": len(meals)}


def _fix_recipe(value):
    """Copies the recipe book's facts over whatever the model wrote."""
    if isinstance(value, dict):
        r = RECIPES.get(value.get("id"))
        if r is not None:
            value.update({k: r[k] for k in ("title", "minutes", "cost", "diet", "summary")
                          if k in value})
        for v in value.values():
            _fix_recipe(v)
    elif isinstance(value, list):
        value[:] = [v for v in value
                    if not (isinstance(v, dict) and "id" in v and v["id"] not in RECIPES)]
        for v in value:
            _fix_recipe(v)


def enforce_facts(messages: list) -> list:
    """Anything that must not vary belongs in the host, not the prompt.

    The model is asked to copy recipe facts and add up the plan. Here the host
    makes sure: titles, times and costs come from the recipe book, unknown
    recipes are dropped, and the plan's shopping list and cost are recomputed.
    """
    out = []
    for m in messages:
        m = copy.deepcopy(m)
        out.append(m)
        if "createSurface" in m and "dataModel" in m["createSurface"]:
            data = m["createSurface"]["dataModel"]
            _fix_recipe(data)
            if isinstance(data.get("plan"), dict) and "meals" in data["plan"]:
                data["plan"].update(plan_facts(data["plan"]["meals"]))
        elif "updateDataModel" in m:
            u = m["updateDataModel"]
            path, value = u.get("path", "/"), u.get("value")
            _fix_recipe(value)
            if path == "/plan" and isinstance(value, dict) and "meals" in value:
                value.update(plan_facts(value["meals"]))
            elif path == "/plan/meals" and isinstance(value, list):
                for key, fact in plan_facts(value).items():
                    out.append({"version": "1.0", "updateDataModel": {
                        "surfaceId": u["surfaceId"], "path": f"/plan/{key}", "value": fact}})
    return out


# ------------------------------------------------------------------ models
class GeminiModel:
    """Calls Gemini through the google-genai package (needs GEMINI_API_KEY)."""

    name = "gemini"

    def __init__(self, model: str | None = None):
        from google import genai
        self.client = genai.Client()
        self.model = model or os.environ.get("GEMINI_MODEL", "gemini-flash-latest")

    def stream(self, system: str, history: list):
        from google.genai import types
        contents = [types.Content(role=t["role"], parts=[types.Part(text=t["text"])])
                    for t in history]
        for chunk in self.client.models.generate_content_stream(
                model=self.model, contents=contents,
                config=types.GenerateContentConfig(system_instruction=system)):
            if chunk.text:
                yield chunk.text


# ------------------------------------------------------------------ one session
class Session:
    """One user's conversation: the model's history and the surfaces it drew."""

    def __init__(self, model):
        self.model = model
        self.state = PROCESSOR.create_state()
        self.history: list[dict] = []

    def say(self, text: str):
        """The user typed something."""
        yield from self._turn(text)

    def press(self, action: dict, data_model: dict | None = None):
        """The user pressed something: describe it to the model in words."""
        event = action.get("action", action)
        note = (f"[The user pressed {event.get('name')} on surface "
                f"{event.get('surfaceId')} with {json.dumps(event.get('context', {}))}]")
        if data_model:
            note += f"\n[The client's data model: {json.dumps(data_model)}]"
        yield from self._turn(note)

    def _turn(self, user_text: str, model=None):
        model = model or self.model
        self.history.append({"role": "user", "text": user_text})
        stream = PROCESSOR.open_stream(state=self.state)
        raw = []
        try:
            for chunk in model.stream(system_prompt(), self.history):
                raw.append(chunk)
                yield from self._events(stream.feed(chunk))
            yield from self._events(stream.close())
        except Exception as error:          # the reply broke a rule of the catalog
            print(f"Rejected the model's reply: {error}")
            yield ("text", "Sorry, I could not draw that. Please try again.")
        reply = "".join(raw)
        self.history.append({"role": "model", "text": reply})
        if "<a2ui>" in reply:
            yield ("express", reply)

    def _events(self, parts):
        for part in parts:
            if isinstance(part, TextPart) and part.text.strip():
                yield ("text", part.text)
            elif isinstance(part, A2uiPart) and part.a2ui:
                yield ("a2ui", enforce_facts(to_message_dicts(part.a2ui)))
