"""One JSON line per turn: what happened, how long it took (Chapter 25).

Wrap the model with TimedModel, call logged_respond instead of
agent.respond, and read the log with report().
"""
import hashlib
import json
import time
from collections import Counter

from a11y_lint import lint
from a2ui_checks import unresolved_paths
from shophelp_guard import check_outgoing

REJECTED = "Your last reply could not be shown: "


class TimedModel:
    """Wraps any model and remembers how long each call took."""

    def __init__(self, inner):
        self.inner, self.timings = inner, []

    def reply(self, system_prompt, history):
        start = time.perf_counter()
        try:
            return self.inner.reply(system_prompt, history)
        finally:
            self.timings.append(round((time.perf_counter() - start) * 1000))


def logged_respond(agent, session, user_text, log_path):
    """Calls agent.respond and appends one record to the log."""
    agent.model.timings.clear()
    seen = len(agent.history)
    start = time.perf_counter()
    text, messages = agent.respond(user_text)
    errors = [t["text"][len(REJECTED):].split("\n")[0][:200]
              for t in agent.history[seen:]
              if t["role"] == "user" and t["text"].startswith(REJECTED)]
    record = {
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
        # Who and what, without personal data: a hash and a length.
        "session": hashlib.sha256(session.encode()).hexdigest()[:10],
        "chars_in": len(user_text),
        "attempts": len(agent.model.timings),
        "model_ms": agent.model.timings,
        "total_ms": round((time.perf_counter() - start) * 1000),
        "rejections": errors,
        "fallback": not messages and bool(errors),
        "surfaces": sorted({b["surfaceId"] for m in messages
                            for b in m.values()
                            if isinstance(b, dict) and "surfaceId" in b}),
        "components": sum(len(b.get("components", []))
                          for m in messages for b in m.values()
                          if isinstance(b, dict)),
        "guard": check_outgoing(messages),
        "a11y": lint(messages),
        "unresolved": unresolved_paths(messages),
    }
    with open(log_path, "a") as f:
        f.write(json.dumps(record) + "\n")
    return text, messages


def report(log_path):
    """Summarises a log: the numbers to watch every week."""
    rows = [json.loads(line) for line in open(log_path)]
    n = len(rows)
    pct = lambda k: f"{100 * k / n:.0f}%"
    print(f"turns: {n}")
    print(f"first reply accepted: {pct(sum(r['attempts'] == 1 for r in rows))}")
    print(f"needed a repair:      {pct(sum(r['attempts'] > 1 and not r['fallback'] for r in rows))}")
    print(f"fell back to text:    {pct(sum(r['fallback'] for r in rows))}")
    for key in ("guard", "a11y", "unresolved"):
        print(f"turns with {key} findings: {pct(sum(bool(r[key]) for r in rows))}")
    reasons = Counter(e.split(":")[0][:60] for r in rows for e in r["rejections"])
    print("most common rejections:")
    for reason, count in reasons.most_common(3):
        print(f"  {count} x {reason}")
    times = sorted(r["total_ms"] for r in rows)
    print(f"total time: median {times[n // 2]} ms, slowest {times[-1]} ms")
