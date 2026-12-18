"""The Dinner Planner server: the agent and both clients, on one port.

    python server/app.py                 # demo model, no API key needed
    python server/app.py --gemini        # Gemini (needs GEMINI_API_KEY)
    python server/app.py --port 8090

    GET  /                  the React client (web/dist)
    GET  /flutter/          the Flutter client (flutter/build/web)
    GET  /api/info          which model is answering
    GET  /api/catalog       the catalog the agent is checked against
    GET  /api/examples      one example surface per Dinner Planner component
    POST /api/sample        plays the sample week into a new session
    POST /api/chat          {session, text} or {session, message: {action}}

The two POST routes answer with server-sent events, one per piece of the
reply, as the model writes it:

    event: text     data: {"text": "..."}          words for the chat
    event: a2ui     data: {"messages": [...]}      A2UI messages to apply
    event: express  data: {"express": "..."}       what the model wrote
    event: done     data: {}

A client that sends "Accept: application/json" gets the whole reply at once
instead, as {"text": "...", "messages": [...], "express": "..."}.
"""
from __future__ import annotations

import argparse
import json
import mimetypes
import pathlib
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from demo_model import DemoModel                         # noqa: E402
from planner import CATALOG_DOC, ROOT, GeminiModel, Session  # noqa: E402

WEB = ROOT / "web" / "dist"
FLUTTER = ROOT / "flutter" / "build" / "web"
EXAMPLES = json.loads((ROOT / "catalog" / "examples.json").read_text(encoding="utf-8"))

# The sample week the web client opens on: one request and two choices.
SAMPLE = [
    ("say", "Dinners for four, Monday to Thursday, vegetarian, nothing over 40 minutes."),
    ("press", {"name": "choose_recipe", "surfaceId": "recipes",
               "context": {"id": "lemon-chickpea-stew"}}),
    ("press", {"name": "choose_recipe", "surfaceId": "recipes",
               "context": {"id": "spinach-ricotta-pasta"}}),
]

SESSIONS: dict[str, Session] = {}
OPTIONS = argparse.Namespace(gemini=False)


def new_model():
    return GeminiModel() if OPTIONS.gemini else DemoModel()


def session_for(session_id: str) -> Session:
    if session_id not in SESSIONS:
        SESSIONS[session_id] = Session(new_model())
    return SESSIONS[session_id]


class Handler(BaseHTTPRequestHandler):
    server_version = "DinnerPlanner/1.0"

    def log_message(self, fmt, *args):          # one short line per request
        if "/assets/" not in self.path:
            sys.stderr.write(f"  {self.command} {self.path} {args[1] if len(args) > 1 else ''}\n")

    def end_headers(self):
        # Lets a client served from elsewhere (flutter run, npm run dev) call us.
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Accept")
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(204)
        self.end_headers()

    # ------------------------------------------------------------ GET
    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/api/info":
            return self.send_json({"model": "gemini" if OPTIONS.gemini else "demo"})
        if path == "/api/catalog":
            return self.send_json(CATALOG_DOC)
        if path == "/api/examples":
            return self.send_json(EXAMPLES)
        if path == "/flutter":
            return self.redirect("/flutter/")
        if path.startswith("/flutter/"):
            return self.send_static(FLUTTER, path[len("/flutter/"):], "Flutter",
                                    "python quickstart.py flutter")
        return self.send_static(WEB, path.lstrip("/"), "React", "python quickstart.py react")

    def send_static(self, folder: pathlib.Path, rel: str, name: str, how: str):
        if not folder.exists():
            return self.send_text(503, f"The {name} client is not built yet. Run: {how}\n")
        target = (folder / (rel or "index.html")).resolve()
        if not target.is_relative_to(folder.resolve()) or not target.is_file():
            target = folder / "index.html"           # a client-side route
        body = target.read_bytes()
        kind = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
        if target.suffix in (".js", ".mjs"):
            kind = "text/javascript"
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    # ------------------------------------------------------------ POST
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
        session_id = body.get("session", "default")
        if self.path == "/api/sample":
            SESSIONS[session_id] = session = Session(DemoModel(delay=0))
            events = self.sample(session)
        elif self.path == "/api/chat":
            session = session_for(session_id)
            data_model = (body.get("metadata") or {}).get("a2uiRendererDataModel")
            if body.get("message", {}).get("action"):
                events = session.press(body["message"]["action"], data_model)
            elif body.get("message", {}).get("error"):
                print(f"  The client reported: {body['message']['error']}")
                events = iter([])
            else:
                events = session.say(body.get("text", ""))
        else:
            return self.send_text(404, "Not found\n")
        try:
            if "application/json" in (self.headers.get("Accept") or ""):
                return self.send_whole(events)
            self.send_stream(events)
        except (BrokenPipeError, ConnectionResetError):
            pass                            # the page was closed mid-reply

    def sample(self, session: Session):
        for kind, value in SAMPLE:
            if kind == "say":
                yield ("user", value)
                yield from session.say(value)
            else:
                yield ("action", value)
                yield from session.press({"action": value})
        if OPTIONS.gemini:                 # keep the history, change the model
            session.model = new_model()

    def send_stream(self, events):
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        for kind, value in events:
            key = {"a2ui": "messages", "action": "action"}.get(kind, kind)
            self.event(kind, {key: value})
        self.event("done", {})

    def send_whole(self, events):
        text, messages, express, lines = [], [], [], []
        for kind, value in events:
            if kind == "text":
                text.append(value)
            elif kind == "a2ui":
                messages.extend(value)
            elif kind == "express":
                express.append(value)
            elif kind == "user":
                if text:
                    lines.append({"fromUser": False, "text": "".join(text).strip()})
                    text = []
                lines.append({"fromUser": True, "text": value})
        if lines and text:
            lines.append({"fromUser": False, "text": "".join(text).strip()})
        self.send_json({"text": "".join(text).strip(), "messages": messages,
                        "express": "\n\n".join(express), "lines": lines})

    def event(self, name: str, data: dict):
        self.wfile.write(f"event: {name}\ndata: {json.dumps(data)}\n\n".encode())
        self.wfile.flush()

    def send_json(self, data, status=200):
        body = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def send_text(self, status: int, text: str):
        body = text.encode()
        self.send_response(status)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def redirect(self, to: str):
        self.send_response(301)
        self.send_header("Location", to)
        self.end_headers()


def main(argv=None):
    parser = argparse.ArgumentParser(description="Dinner Planner: an A2UI sample app")
    parser.add_argument("--gemini", action="store_true",
                        help="answer with Gemini (needs GEMINI_API_KEY) instead of the demo model")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8080)
    parser.parse_args(argv, namespace=OPTIONS)
    if OPTIONS.gemini:
        GeminiModel()                       # fail now, not on the first message
    print(f"→ Dinner Planner on port {OPTIONS.port}")
    print(f"  React:   http://{OPTIONS.host}:{OPTIONS.port}"
          + ("" if WEB.exists() else "   (not built)"))
    print(f"  Flutter: http://{OPTIONS.host}:{OPTIONS.port}/flutter/"
          + ("" if FLUTTER.exists() else "   (not built)"))
    print("  Model:   " + ("Gemini, " + GeminiModel().model if OPTIONS.gemini
                           else "demo model (no API key needed; add --gemini for Gemini)"))
    print("  Press Ctrl+C to stop.")
    try:
        ThreadingHTTPServer((OPTIONS.host, OPTIONS.port), Handler).serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
