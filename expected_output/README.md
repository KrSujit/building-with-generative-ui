# Expected output

What you should see when you run each example. Every screenshot here comes from a real run of the code in this repository, on Linux in December 2026, with the versions pinned in `requirements.txt`, `shophelp-web/package.json` and `shophelp_flutter/pubspec.yaml`.

Timings (`06`, `08`, `19`–`21`) and dates depend on your machine and the day, so your numbers will differ. Everything else should match.

## The apps

### React client: the order card (Chapter 18)

![React client: the order card (Chapter 18)](screenshots/web-01-order-card.png)

### React client: after tapping Track parcel

![React client: after tapping Track parcel](screenshots/web-02-after-track-parcel.png)

### Flutter client in Chrome: the order card (Chapter 19)

![Flutter client in Chrome: the order card (Chapter 19)](screenshots/flutter-01-order-card.png)

### Flutter client: after tapping Track parcel

![Flutter client: after tapping Track parcel](screenshots/flutter-02-after-track-parcel.png)

### Finished app: the order card from the OrderCard macro (Chapter 26)

![Finished app: the order card from the OrderCard macro (Chapter 26)](screenshots/app-01-order-card.png)

### Finished app: the return form

![Finished app: the return form](screenshots/app-02-return-form.png)

### Finished app: confirming the return

![Finished app: confirming the return](screenshots/app-03-return-confirm.png)

### Finished app: the return booked

![Finished app: the return booked](screenshots/app-04-return-done.png)

### The return form audited by axe, before the fixes (Chapter 24)

![The return form audited by axe, before the fixes (Chapter 24)](screenshots/web-a11y-before.png)

### The same form after the fixes

![The same form after the fixes](screenshots/web-a11y-after.png)

### Notebook, Chapter 10: the order status card

![Notebook, Chapter 10: the order status card](screenshots/notebook-ch10-order-status.png)

### Notebook, Chapter 11: the order card

![Notebook, Chapter 11: the order card](screenshots/notebook-ch11-order-card.png)

### Notebook, Chapter 12: the order card with a list of order lines

![Notebook, Chapter 12: the order card with a list of order lines](screenshots/notebook-ch12-order-card-with-lines.png)

### Notebook, Chapter 12: the returns form

![Notebook, Chapter 12: the returns form](screenshots/notebook-ch12-returns-form.png)

### Notebook, Chapter 13: the completed returns form

![Notebook, Chapter 13: the completed returns form](screenshots/notebook-ch13-returns-form-complete.png)

### Notebook, Chapter 13: the return booked

![Notebook, Chapter 13: the return booked](screenshots/notebook-ch13-return-booked.png)

### Notebook, Chapter 14: the agent's card after the repair loop fixed it

![Notebook, Chapter 14: the agent's card after the repair loop fixed it](screenshots/notebook-ch14-agent-card-after-repair.png)

### Notebook, Chapter 16: the card drawn by the OrderCard macro

![Notebook, Chapter 16: the card drawn by the OrderCard macro](screenshots/notebook-ch16-order-card-macro.png)

## Scripts, servers and tests

Each `.txt` file is the exact output; the `.png` beside it is the same output as a terminal screenshot.

| Example | Chapter | Output |
| --- | --- | --- |
| The Python test suite | 25 | [screenshot](01-pytest.png) · [text](01-pytest.txt) |
| Security guard demo | 23 | [screenshot](02-guard-demo.png) · [text](02-guard-demo.txt) |
| Turn log report | 25 | [screenshot](03-log-demo.png) · [text](03-log-demo.txt) |
| Evaluation harness | 25 | [screenshot](04-evaluate.png) · [text](04-evaluate.txt) |
| Accessibility test surfaces | 24 | [screenshot](05-a11y-surfaces.png) · [text](05-a11y-surfaces.txt) |
| Validation timing | 24 | [screenshot](06-validate-timing.png) · [text](06-validate-timing.txt) |
| Web server for the clients (`python shophelp_server.py`, then a request) | 18 | [screenshot](07-shophelp-server.png) · [text](07-shophelp-server.txt) |
| Streaming over server-sent events (`python shophelp_stream.py`, then the client) | 21 | [screenshot](08-stream-client.png) · [text](08-stream-client.txt) |
| A2A client against `python shophelp_a2a.py` | 21 | [screenshot](09-a2a-client.png) · [text](09-a2a-client.txt) |
| A2A client that cannot draw | 21 | [screenshot](10-a2a-client-text-only.png) · [text](10-a2a-client-text-only.txt) |
| A2A client with the basic catalog only | 21 | [screenshot](11-a2a-client-basic-only.png) · [text](11-a2a-client-basic-only.txt) |
| MCP host drawing A2UI | 22 | [screenshot](12-mcp-host.png) · [text](12-mcp-host.txt) |
| Text-only MCP host | 22 | [screenshot](13-mcp-host-text.png) · [text](13-mcp-host-text.txt) |
| The finished app (`python shophelp_app.py --demo`, then a request) | 26 | [screenshot](14-shophelp-app.png) · [text](14-shophelp-app.txt) |
| React client tests | 18, 20, 21, 23 | [screenshot](15-web-tests.png) · [text](15-web-tests.txt) |
| Flutter client tests | 19, 24 | [screenshot](16-flutter-tests.png) · [text](16-flutter-tests.txt) |
| axe audit, before the accessibility fixes | 24 | [screenshot](17-axe-before.png) · [text](17-axe-before.txt) |
| axe audit, after the fixes | 24 | [screenshot](18-axe-after.png) · [text](18-axe-after.txt) |
| Render timing | 24 | [screenshot](19-render-timing.png) · [text](19-render-timing.txt) |
| Update timing | 24 | [screenshot](20-update-timing.png) · [text](20-update-timing.txt) |
| Template timing | 24 | [screenshot](21-template-timing.png) · [text](21-template-timing.txt) |

## Notebooks

The notebooks in `../notebooks/` are saved with their outputs, so GitHub and Colab show the expected result under every cell before you run anything. Cells that need a Gemini key (Chapters 5 and 6) have no saved output; a note under each says what to expect.
