"""Produce a small turn log with the simulated model, then summarise it."""
import contextlib
import io
import os

from evaluate import CASES, SimulatedModel
from shophelp_agent import ShopHelpAgent
from turn_log import TimedModel, logged_respond, report

LOG = "turns.jsonl"
if os.path.exists(LOG):
    os.remove(LOG)
for run in range(40):
    case = CASES[run % 2]
    agent = ShopHelpAgent(TimedModel(SimulatedModel(case, run)))
    with contextlib.redirect_stdout(io.StringIO()):     # hide repair prints
        logged_respond(agent, f"user-{run}", case["ask"], LOG)
report(LOG)
