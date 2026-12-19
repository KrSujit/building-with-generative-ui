"""ShopHelp over server-sent events (Chapter 21).

    python shophelp_stream.py        # http://localhost:8001/chat/stream (--port N to change)

POST /chat/stream with {"session", "text" or "message", "metadata"}.
The answer is a stream of events:
    event: text    data: {"text": "..."}         a piece of the agent's words
    event: a2ui    data: {"messages": [...]}     A2UI messages, ready to apply
    event: done    data: {}
"""

import json
import re
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from a2ui.parser import A2uiPart, TextPart, to_message_dicts

from shophelp_catalog import make_catalog_processor

PORT = int(sys.argv[sys.argv.index("--port") + 1]) if "--port" in sys.argv else 8001


def demo_tokens(text):
    """Pretends to be a streaming model: the reply arrives a few characters at a time."""
    match = re.search(r"\b([A-Z]\d{4})\b", text.upper())
    if not match:
        reply = "I can help with your orders. Try: Where is my order A1042?"
    else:
        order_id = match.group(1)
        reply = (f"Let me look that up. Order {order_id} left our warehouse on Monday "
                 f"and is with the courier now.\n<a2ui>\n"
                 f'surface("order_{order_id}")\n'
                 "$/order = {stage: 2}\n"
                 "root = Card(body)\n"
                 "body = Column([title, progress])\n"
                 f'title = Text("### Order {order_id}")\n'
                 'progress = DeliveryProgress(["Ordered", "Shipped", "Out for delivery", '
                 '"Delivered"], $/order/stage)\n</a2ui>\n'
                 "Anything else I can help with?")
    for i in range(0, len(reply), 8):
        time.sleep(0.03)                      # a model writes about 250 characters a second
        yield reply[i:i + 8]


SESSIONS = {}   # session id -> (processor, state)


class Handler(BaseHTTPRequestHandler):
    def event(self, name, data):
        self.wfile.write(f"event: {name}\ndata: {json.dumps(data)}\n\n".encode())
        self.wfile.flush()                    # send it now, do not wait for more

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        session = body.get("session", "default")
        if session not in SESSIONS:
            caps = body.get("metadata", {}).get("a2uiRendererCapabilities")
            processor = make_catalog_processor(caps)
            SESSIONS[session] = (processor, processor.create_state())
        processor, state = SESSIONS[session]

        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()

        stream = processor.open_stream(state=state)
        text = body.get("text") or json.dumps(body.get("message"))
        for chunk in demo_tokens(text):
            self.send_parts(stream.feed(chunk))
        self.send_parts(stream.close())
        self.event("done", {})

    def send_parts(self, parts):
        for part in parts:
            if isinstance(part, TextPart) and part.text:
                self.event("text", {"text": part.text})
            elif isinstance(part, A2uiPart):
                self.event("a2ui", {"messages": to_message_dicts(part.a2ui)})


if __name__ == "__main__":
    print(f"ShopHelp streaming agent on http://localhost:{PORT}/chat/stream")
    ThreadingHTTPServer(("localhost", PORT), Handler).serve_forever()
