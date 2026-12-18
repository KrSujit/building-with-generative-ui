"""Evaluate ShopHelp on realistic requests, many times each (Chapter 25).

    python evaluate.py               # simulated model: shows the harness
    python evaluate.py --gemini      # the real thing (needs GEMINI_API_KEY)

Each case is asked RUNS times with a fresh agent. For each case we count
how often the first reply was accepted, how often the agent fell back to
words, how often the expectations held, and how alike the surfaces were.
"""
import itertools
import random
import statistics
import sys

from a11y_lint import lint
from a2ui_checks import similarity, structure, unresolved_paths
from shophelp_agent import GeminiModel, ShopHelpAgent
from shophelp_guard import check_outgoing
from turn_log import REJECTED

RUNS = 10

CASES = [
    {"name": "track order", "ask": "Where is my order A1042?",
     "expect": {"surface": "order_A1042", "has": ["Card", "Button"],
                "action": "track_order"}},
    {"name": "greeting", "ask": "Hello!",
     "expect": {"surface": None}},
]


def check(case, text, messages):
    """Return the list of expectations this reply broke."""
    exp, broken = case["expect"], []
    ids = {b["surfaceId"] for m in messages for b in m.values()
           if isinstance(b, dict) and "surfaceId" in b}
    if exp["surface"] is None:
        if ids:
            broken.append("drew a surface where words were enough")
        return broken
    if exp["surface"] not in ids:
        broken.append(f"no surface {exp['surface']}")
    shape = structure(messages, exp["surface"]) if ids else []
    broken += [f"no {k}" for k in exp.get("has", []) if k not in shape]
    if exp.get("action") and f'"{exp["action"]}"' not in str(messages).replace("'", '"'):
        broken.append(f"no {exp['action']} action")
    broken += [f"path {p}" for p in unresolved_paths(messages)]
    broken += [f"a11y: {p}" for p in lint(messages)]
    broken += [f"guard: {p}" for p in check_outgoing(messages)]
    return broken


def evaluate(make_model):
    for case in CASES:
        first_ok = fallback = passed = 0
        shapes, failures = [], []
        for run in range(RUNS):
            agent = ShopHelpAgent(make_model(case, run))
            text, messages = agent.respond(case["ask"])
            rejected = any(t["text"].startswith(REJECTED) for t in agent.history)
            first_ok += not rejected
            fallback += rejected and not messages
            broken = check(case, text, messages)
            passed += not broken
            failures += broken
            if messages:
                shapes.append(structure(messages))
        pairs = list(itertools.combinations(shapes, 2))
        alike = statistics.mean(similarity(a, b) for a, b in pairs) if pairs else 1.0
        print(f"{case['name']:12} first try {first_ok}/{RUNS}  "
              f"fallback {fallback}/{RUNS}  passed {passed}/{RUNS}  "
              f"alike {alike:.2f}")
        for problem, count in sorted({f: failures.count(f) for f in failures}.items(),
                                     key=lambda kv: -kv[1])[:4]:
            print(f"    {count} x {problem}")


# ------------------------------------------------ a simulated model
# Stands in for a real model so the harness can be shown without an API
# key. The replies and their proportions are invented for illustration.
CARD = '''Here it is.
<a2ui>
surface("order_A1042")
$/order = {id: "A1042", status: "Shipped"}
root = Card(Column([Text("### Order A1042"), Text($/order/status),
    Button(Text("Track parcel"), variant="primary",
           action=Event("track_order", {orderId: $/order/id}))]))
</a2ui>'''
SIMULATED = {
    "track order": [
        CARD,
        CARD.replace('Text($/order/status)',
                     'Row([Icon("check"), Text($/order/status)])'),
        CARD.replace('Text($/order/status)', 'Text($/order/staus)'),
        CARD.replace('Button(Text("Track parcel"),', 'Button(Icon("arrowForward"),'),
        CARD.replace('Text($/order/status)',
                     'Row([Icon("truck"), Text($/order/status)])'),
    ],
    "greeting": ["Hello! How can I help with your order today?"] * 4 + [
        CARD.replace("Here it is.", "Hello! Here is your latest order.")],
}


class SimulatedModel:
    def __init__(self, case, run):
        self.choices = SIMULATED[case["name"]]
        self.random = random.Random(f"{case['name']}-{run}")

    def reply(self, system_prompt, history):
        return self.random.choice(self.choices)


if __name__ == "__main__":
    if "--gemini" in sys.argv:
        import os
        if not os.environ.get("GEMINI_API_KEY"):
            sys.exit("Set GEMINI_API_KEY first (Section 6.6), or run without --gemini.")
        evaluate(lambda case, run: GeminiModel())
    else:
        evaluate(SimulatedModel)
