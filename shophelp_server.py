"""A minimal web server for ShopHelp (Chapter 18).

    python shophelp_server.py            # a rule-based demo model, no API key
    python shophelp_server.py --gemini   # Gemini (needs GEMINI_API_KEY)

POST /chat with a JSON body, one of:
    {"session": "s1", "text": "Where is my order A1042?", "metadata": {...}}
    {"session": "s1", "message": {"version": "1.0", "action": {...}}, "metadata": {...}}
The answer is {"text": "...", "messages": [A2UI messages]}.

Chapter 21 replaces this simple protocol with real A2UI transports.
"""

import json
import re
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from a2ui.parser import to_message_dicts, to_message_models

from shophelp_agent import GeminiModel, ShopHelpAgent
from shophelp_macros import ORDERS, make_macro_processor

BASIC_ID = "https://a2ui.org/specification/v1_0/catalogs/basic/catalog.json"


class DemoModel:
    """Pretends to be a model: draws an OrderCard when it sees an order number."""

    def reply(self, system_prompt, history):
        text = history[-1]["text"]
        if text.startswith("[The user used"):
            return "Thanks, I have passed that on."
        match = re.search(r"\b([A-Z]\d{4})\b", text.upper())
        if not match:
            return "I can help with your orders. Try: Where is my order A1042?"
        order_id = match.group(1)
        return (f"Here is order {order_id}.\n<a2ui>\n"
                f'surface("order_{order_id}")\n'
                f'root = OrderCard("{order_id}", '
                f'Event("track_order", {{orderId: "{order_id}"}}))\n</a2ui>')


class ShopHelpWebAgent(ShopHelpAgent):
    def on_action(self, action):
        event = action["action"]
        if event["name"] != "track_order":
            return super().on_action(action)
        order_id = event["context"]["orderId"]
        ORDERS[order_id]["status"] = "Out for delivery"   # the carrier's answer
        again = {"version": "1.0", "updateComponents": {
            "surfaceId": event["surfaceId"],
            "components": [{"id": "root", "component": "OrderCard",
                            "order_id": order_id,
                            "on_track": {"event": {"name": "track_order",
                                                   "context": {"orderId": order_id}}}}]}}
        messages = self.expander.transform_to_transport(to_message_models([again]))
        return f"Order {order_id} is out for delivery.", to_message_dicts(messages)


SESSIONS = {}
USE_GEMINI = "--gemini" in sys.argv
PORT = int(sys.argv[sys.argv.index("--port") + 1]) if "--port" in sys.argv else 8000


def agent_for(session_id):
    if session_id not in SESSIONS:
        processor, expander = make_macro_processor()
        model = GeminiModel() if USE_GEMINI else DemoModel()
        SESSIONS[session_id] = ShopHelpWebAgent(model, processor=processor,
                                                expander=expander)
    return SESSIONS[session_id]


def can_draw(metadata):
    """True if the renderer said it supports the basic catalog (or said nothing)."""
    caps = (metadata or {}).get("a2uiRendererCapabilities")
    if caps is None:
        return True
    return BASIC_ID in caps.get("1.0", {}).get("supportedCatalogIds", [])


class Handler(BaseHTTPRequestHandler):
    def end_headers(self):
        # Let a page on another port, such as a Flutter web app, call the agent.
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(204)
        self.end_headers()

    def do_POST(self):
        if self.path != "/chat":
            self.send_error(404)
            return
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        agent = agent_for(body.get("session", "default"))
        if "message" in body and "error" in body["message"]:
            note = json.dumps(body["message"]["error"])
            text, messages = agent.respond(f"[The renderer reported an error: {note}]")
        elif "message" in body:
            text, messages = agent.on_action(body["message"])
        else:
            text, messages = agent.respond(body["text"])
        if not can_draw(body.get("metadata")):
            messages = []
        reply = json.dumps({"text": text, "messages": messages}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(reply)))
        self.end_headers()
        self.wfile.write(reply)


if __name__ == "__main__":
    print(f"ShopHelp agent on http://localhost:{PORT}/chat")
    ThreadingHTTPServer(("localhost", PORT), Handler).serve_forever()
