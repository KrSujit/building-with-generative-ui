# Building with Generative UI — companion code

The code for *Building with Generative UI: Agent-Driven Interfaces with A2UI 1.0*. Every program and listing in the book is here, with the package versions it was tested with (Appendix D).

## Expected output

Every example has its expected output, with screenshots, in [`expected_output/`](expected_output/README.md): the React and Flutter apps, the A2UI cards the notebooks draw, and a terminal screenshot of every script, server and test run. The notebooks are saved with their outputs too.

![The React client showing the order card](expected_output/screenshots/web-01-order-card.png)

The screenshots from the book itself, of the tools and Chapter 9's Dinner Planner sample, are in [`book_screenshots/`](book_screenshots/README.md).

## Run it in Colab (nothing to install)

Parts I, III and IV run in Google Colab. Open a chapter's notebook from the `notebooks/` folder; its first cell clones this repository and installs the packages.

| Chapter | Notebook |
| --- | --- |
| 1. Why agents need interfaces | [`ch01-why-agents`](notebooks/ch01-why-agents.ipynb) · [Open in Colab](https://colab.research.google.com/github/KrSujit/building-with-generative-ui/blob/main/notebooks/ch01-why-agents.ipynb) |
| 2. The Python you need | [`ch02-python`](notebooks/ch02-python.ipynb) · [Open in Colab](https://colab.research.google.com/github/KrSujit/building-with-generative-ui/blob/main/notebooks/ch02-python.ipynb) |
| 3. JSON and JSON Schema | [`ch03-json`](notebooks/ch03-json.ipynb) · [Open in Colab](https://colab.research.google.com/github/KrSujit/building-with-generative-ui/blob/main/notebooks/ch03-json.ipynb) |
| 4. How user interfaces work | [`ch04-user-interfaces`](notebooks/ch04-user-interfaces.ipynb) · [Open in Colab](https://colab.research.google.com/github/KrSujit/building-with-generative-ui/blob/main/notebooks/ch04-user-interfaces.ipynb) |
| 5. How language models and agents work (needs a Gemini key) | [`ch05-models-and-agents`](notebooks/ch05-models-and-agents.ipynb) · [Open in Colab](https://colab.research.google.com/github/KrSujit/building-with-generative-ui/blob/main/notebooks/ch05-models-and-agents.ipynb) |
| 6. Your workbench (needs a Gemini key) | [`ch06-workbench`](notebooks/ch06-workbench.ipynb) · [Open in Colab](https://colab.research.google.com/github/KrSujit/building-with-generative-ui/blob/main/notebooks/ch06-workbench.ipynb) |
| 7. Principles of generative UI | [`ch07-principles`](notebooks/ch07-principles.ipynb) · [Open in Colab](https://colab.research.google.com/github/KrSujit/building-with-generative-ui/blob/main/notebooks/ch07-principles.ipynb) |
| 10. Messages and surfaces | [`ch10-messages`](notebooks/ch10-messages.ipynb) · [Open in Colab](https://colab.research.google.com/github/KrSujit/building-with-generative-ui/blob/main/notebooks/ch10-messages.ipynb) |
| 11. Components and layout | [`ch11-components`](notebooks/ch11-components.ipynb) · [Open in Colab](https://colab.research.google.com/github/KrSujit/building-with-generative-ui/blob/main/notebooks/ch11-components.ipynb) |
| 12. The data model and bindings | [`ch12-data`](notebooks/ch12-data.ipynb) · [Open in Colab](https://colab.research.google.com/github/KrSujit/building-with-generative-ui/blob/main/notebooks/ch12-data.ipynb) |
| 13. Actions, functions and validation | [`ch13-actions`](notebooks/ch13-actions.ipynb) · [Open in Colab](https://colab.research.google.com/github/KrSujit/building-with-generative-ui/blob/main/notebooks/ch13-actions.ipynb) |
| 14. The Agent SDK | [`ch14-agent`](notebooks/ch14-agent.ipynb) · [Open in Colab](https://colab.research.google.com/github/KrSujit/building-with-generative-ui/blob/main/notebooks/ch14-agent.ipynb) |
| 15. Inference formats | [`ch15-formats`](notebooks/ch15-formats.ipynb) · [Open in Colab](https://colab.research.google.com/github/KrSujit/building-with-generative-ui/blob/main/notebooks/ch15-formats.ipynb) |
| 16. Macros | [`ch16-macros`](notebooks/ch16-macros.ipynb) · [Open in Colab](https://colab.research.google.com/github/KrSujit/building-with-generative-ui/blob/main/notebooks/ch16-macros.ipynb) |
| 17. How renderers work | [`ch17-renderers`](notebooks/ch17-renderers.ipynb) · [Open in Colab](https://colab.research.google.com/github/KrSujit/building-with-generative-ui/blob/main/notebooks/ch17-renderers.ipynb) |

`notebooks/data/` holds the files each chapter saves for the next (`order_status.jsonl`, `order_card.jsonl`, `order_card_v2.jsonl`, `returns_form.jsonl`, `return_booked.jsonl`), so any notebook can be started on its own. For a Gemini key, add `GEMINI_API_KEY` under Colab's *Secrets* (the key icon).

## Run it on your computer (Parts V and VI)

You need Python 3.11 or later (3.15.3 and 3.11 tested), Node.js 22.12 or later (26.15.1 LTS and 22.24 tested) and, for the mobile client, Flutter 3.50 or later (3.50.3 tested).

```bash
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pytest -q tests                                       # 11 tests
```

| What | How to run it | Chapter |
| --- | --- | --- |
| Dinner Planner, the first app you run | `cd dinner-planner && python quickstart.py both` (add `--gemini` for a real model) → `http://127.0.0.1:8080`; see `dinner-planner/README.md` | 9 |
| Agent, macros, preview renderer | `shophelp_agent.py`, `shophelp_macros.py`, `a2ui_preview.py` (imported by the notebooks and tests) | 14–17 |
| Web server for the clients | `python shophelp_server.py` (add `--gemini` for a real model) → `http://localhost:8000/chat` | 18 |
| React client | `cd shophelp-web && npm install && npm run dev` · tests: `npm test` | 18, 20 |
| Flutter client | first time: `cd shophelp_flutter && flutter create . && rm -f test/widget_test.dart` (adds the platform folders; the folder holds only `lib/`, `test/` and `pubspec.yaml`); then `flutter pub get && flutter run -d chrome` · tests: `flutter test` | 19, 20, 24 |
| SwiftUI client | see `shophelp_swiftui/README.md` (needs a Mac; not compiled for the book) | 19 |
| Streaming (SSE) | `python shophelp_stream.py`, then `python stream_client.py` | 21 |
| A2A agent | `python shophelp_a2a.py`, then `python a2a_client.py` (`--text-only`, `--basic-only`) | 21 |
| MCP server and host | `python mcp_host.py` (starts `shophelp_mcp.py`; `--text` for a text-only host) | 22 |
| Security guard | `python guard_demo.py` | 23 |
| Accessibility lint and surfaces | `python a11y_surfaces.py` writes `perf/a11y_before.json` and `perf/a11y_after.json`; `python a11y_lint.py` then lints both | 24 |
| Accessibility and timing in a browser | start the React client, then `cd perf && npm install` (it downloads a headless Chrome) and `node axe_check.mjs before` (or `after`), `node render_timing.mjs`, `node update_timing.mjs`, `node template_timing.mjs`; `python perf/validate_timing.py` | 24 |
| Turn logs and evaluation | `python log_demo.py`, `python evaluate.py` | 25 |
| The finished app | `python shophelp_app.py --demo` (add `--gemini` for a real model) | 26 |

Everything except the `--gemini` options runs without an API key: a scripted or rule-based model stands in for the real one.

## What was tested

On Linux in December 2026, with the newest releases at the time (Python 3.15.3 and 3.11, Node.js 26.15.1, Flutter 3.50.3, and the package versions pinned in `requirements.txt`, `package.json` and `pubspec.yaml`): the Python tests (11 pass), every script and server above with its client, the React tests (4 pass) and production build, the Flutter tests (all pass), the Chapter 24 browser scripts in headless Chrome, and every notebook from top to bottom except the cells that call Gemini.
