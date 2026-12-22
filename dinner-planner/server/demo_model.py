"""A stand-in for a language model, so the app runs without an API key.

DemoModel writes the same kind of reply a real model writes for this app:
a sentence or two of text and an Express block, following prompts/flow.md.
It uses simple rules instead of a model, so it understands requests like
"Dinners for four, Monday to Thursday, vegetarian, nothing over 40 minutes"
and the buttons on its own surfaces, and not much else. It does not read
prompts/flow.md: to see an edit to the prompts, run the server with --gemini.
"""
from __future__ import annotations

import json
import re
import time

from planner import DAYS, RECIPES, SERVES, plan_facts

NUMBERS = {w: i for i, w in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve".split())}
DIETS = ["Anything", "Vegetarian", "Vegan", "Gluten-free"]


def ex(value) -> str:
    """A Python value written as an Express literal."""
    if isinstance(value, dict):
        return "{" + ", ".join(f"{k}: {ex(v)}" for k, v in value.items()) + "}"
    if isinstance(value, list):
        return "[" + ", ".join(ex(v) for v in value) + "]"
    return json.dumps(value)


def _number(word: str) -> int | None:
    return int(word) if word.isdigit() else NUMBERS.get(word.lower())


def read_request(text: str) -> dict:
    """What the user said about people, days, diet and time. Missing is None."""
    t = text.lower()
    found: dict = {"people": None, "days": None, "diet": None, "minutes": None}
    num = r"(\d+|" + "|".join(NUMBERS) + r")"
    m = (re.search(num + r"\s+(?:of us|people|adults|guests)", t)
         or re.search(r"\bfor\s+" + num + r"\b(?!\s*(?:nights|days|dinners|min))", t))
    if m:
        found["people"] = _number(m.group(1))
    named = [d for d in DAYS if d.lower() in t]
    span = re.search(r"(" + "|".join(d.lower() for d in DAYS) + r")\s+(?:to|-|through|until)\s+("
                     + "|".join(d.lower() for d in DAYS) + r")", t)
    if span:
        a, b = DAYS.index(span.group(1).title()), DAYS.index(span.group(2).title())
        found["days"] = DAYS[a:b + 1]
    elif named:
        found["days"] = named
    elif m := re.search(num + r"\s+(?:nights|dinners|days)", t):
        found["days"] = DAYS[:_number(m.group(1)) or 1]
    elif "weekend" in t:
        found["days"] = ["Saturday", "Sunday"]
    elif "weeknight" in t or "work week" in t:
        found["days"] = DAYS[:5]
    elif "week" in t:
        found["days"] = DAYS[:]
    if "vegan" in t:
        found["diet"] = "Vegan"
    elif "vegetarian" in t or "veggie" in t:
        found["diet"] = "Vegetarian"
    elif "gluten" in t:
        found["diet"] = "Gluten-free"
    elif "anything" in t or "no diet" in t or "eat everything" in t:
        found["diet"] = "Anything"
    if m := re.search(r"(?:under|over|than|within|max(?:imum)?|less than)\s+(\d+)\s*min", t):
        found["minutes"] = int(m.group(1))
    elif "quick" in t or "fast" in t:
        found["minutes"] = 30
    return found


def matching(diet: str, minutes: int | None) -> list[dict]:
    allowed = {"Vegetarian": {"Vegetarian", "Vegan"}, "Vegan": {"Vegan"},
               "Gluten-free": {"Gluten-free"}}.get(diet)
    return [r for r in RECIPES.values()
            if (allowed is None or r["diet"] in allowed)
            and (minutes is None or r["minutes"] <= minutes)]


class DemoModel:
    """Rule-based replies in the shape prompts/flow.md asks for."""

    name = "demo"

    def __init__(self, delay: float = 0.02):
        self.delay = delay            # seconds between chunks, to look like streaming
        self.people = 2
        self.days: list[str] = []
        self.meals: list[dict] = []
        self.plan_drawn = False
        self.drawn: set[str] = set()   # surfaces on screen that this model drew

    # The one method the agent calls.
    def stream(self, system: str, history: list):
        reply = self.reply(history[-1]["text"])
        for i in range(0, len(reply), 24):
            if self.delay:
                time.sleep(self.delay)
            yield reply[i:i + 24]

    def reply(self, text: str) -> str:
        if text.startswith("[The user pressed find_recipes"):
            ctx = self._context(text)
            diet = (ctx.get("diet") or ["Anything"])
            self.drawn.add("setup")    # pressed, so it is on screen
            return self._recipes(int(ctx.get("people") or 2), list(ctx.get("days") or ["Monday"]),
                                 diet[0] if isinstance(diet, list) else diet, None)
        if text.startswith("[The user pressed choose_recipe"):
            return self._choose(self._context(text).get("id"))
        if text.startswith("[The user pressed"):
            return "Done."
        req = read_request(text)
        planning = re.search(r"dinner|meal|plan|cook|recipe|supper|eat", text.lower())
        if not planning and not any(v is not None for v in req.values()):
            return ("I plan a week of dinners from my recipe book. Try: *Dinners for four, "
                    "Monday to Thursday, vegetarian, nothing over 40 minutes.*")
        if req["people"] is None or req["days"] is None or req["diet"] is None:
            return self._setup(req)
        return self._recipes(req["people"], req["days"], req["diet"], req["minutes"])

    @staticmethod
    def _context(text: str) -> dict:
        m = re.search(r"with (\{.*?\})\]", text)
        return json.loads(m.group(1)) if m else {}

    def _setup(self, req: dict) -> str:
        data = {"people": req["people"] or 2, "days": req["days"] or [],
                "diet": [req["diet"]] if req["diet"] else ["Anything"]}
        day_options = ex([{"label": d, "value": d} for d in DAYS])
        diet_options = ex([{"label": d, "value": d} for d in DIETS])
        self.drawn.add("setup")
        return f"""Happy to help. Fill in the gaps and I'll find recipes.
<a2ui>
surface("setup")
root = Card(body)
body = Column([head, people, days, diet, find])
head = Text("### Plan your dinners")
people = ServingsStepper("People", $/setup/people)
days = ChoicePicker(label="Which days?", options={day_options}, value=$/setup/days, variant="multipleSelection", displayStyle="chips")
diet = ChoicePicker(label="Diet", options={diet_options}, value=$/setup/diet, displayStyle="chips")
find = Button(child=findLabel, action=Event("find_recipes", {{people: $/setup/people, days: $/setup/days, diet: $/setup/diet}}), variant="primary")
findLabel = Text("Find recipes")
$/setup = {ex(data)}
</a2ui>"""

    def _recipes(self, people: int, days: list[str], diet: str, minutes: int | None) -> str:
        self.people, self.days = people, [d for d in DAYS if d in days] or ["Monday"]
        found = matching(diet, minutes)[:4]
        if not found:
            return (f"My recipe book has nothing {diet.lower()} under {minutes} minutes. "
                    "Try a longer time?")
        kind = "" if diet == "Anything" else diet.lower() + " "
        limit = f", all under {minutes} minutes" if minutes else ""
        nights = len(self.days)
        recipes = [{k: r[k] for k in ("id", "title", "minutes", "cost", "diet", "summary")}
                   for r in found]
        # A new answer replaces the old one: delete what is no longer needed.
        clear = "".join(f'deleteSurface("{sid}")\n' for sid in ("setup", "recipes")
                        if sid in self.drawn)
        self.drawn -= {"setup"}
        self.drawn.add("recipes")
        return f"""Here are {len(found)} {kind}dinners for {people}{limit}. Choose one for each of your {nights} night{'s' if nights > 1 else ''}.
<a2ui>
{clear}surface("recipes")
root = Column([head, list])
head = Text("### {(kind.capitalize() or 'Dinner ')}ideas for {people}")
list = List(_template($/recipes, card))
card = RecipeCard($title, $minutes, $cost, Event("choose_recipe", {{id: $id}}), $diet, $summary)
$/recipes = {ex(recipes)}
</a2ui>"""

    def _choose(self, recipe_id: str | None) -> str:
        r = RECIPES.get(recipe_id or "")
        if r is None:
            return "I could not find that recipe."
        planned = {m["day"] for m in self.meals}
        free = [d for d in (self.days or DAYS) if d not in planned]
        if not free:
            return "Every day already has a dinner. Ask me to swap one."
        day = free[0]
        self.meals.append({"day": day, "id": r["id"], "title": r["title"],
                           "minutes": r["minutes"]})
        done = " Every day has a dinner now, and your shopping list is ready." if len(free) == 1 else ""
        text = f"Added {r['title']} on {day}.{done}"
        if self.plan_drawn:      # the workspace exists: only its data changes
            return f"""{text}
<a2ui>
surface("plan")
$/plan/meals = {ex(self.meals)}
</a2ui>"""
        self.plan_drawn = True
        plan = {"people": self.people, "meals": self.meals, **plan_facts(self.meals)}
        return f"""{text}
<a2ui>
surface("plan")
root = Column([head, meals, people, shopHead, items, cost])
head = Text("### Your dinners")
meals = List(_template($/plan/meals, meal))
meal = MealSlot($day, $title, $minutes)
people = ServingsStepper("People", $/plan/people)
shopHead = Text("#### Shopping list")
items = List(_template($/plan/items, item))
item = IngredientRow($name, scaleAmount($amount, {SERVES}, $/plan/people), $unit)
cost = CostSummary("This week", $/plan/perServing, $/plan/people, $/plan/count)
$/plan = {ex(plan)}
</a2ui>"""
