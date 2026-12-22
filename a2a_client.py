"""Talks to the ShopHelp A2A agent with plain JSON-RPC (Chapter 21)."""

import json
import sys
import uuid

import httpx

PORT = int(sys.argv[sys.argv.index("--port") + 1]) if "--port" in sys.argv else 10002
AGENT = f"http://localhost:{PORT}/"
A2UI_EXTENSION = "https://a2ui.org/a2a-extension/a2ui/v1.0"
CAPABILITIES = {"1.0": {"supportedCatalogIds": [
    "https://a2ui.org/specification/v1_0/catalogs/basic/catalog.json",
    "https://shophelp.example/catalogs/v1/catalog.json"]}}


def send(parts, context_id, can_draw=True):
    message = {"role": "ROLE_USER", "messageId": str(uuid.uuid4()),
               "contextId": context_id, "parts": parts}
    headers = {"A2A-Version": "1.0"}
    if can_draw:
        message["metadata"] = {"a2uiRendererCapabilities": CAPABILITIES}
        headers["A2A-Extensions"] = A2UI_EXTENSION
    request = {"jsonrpc": "2.0", "id": 1, "method": "SendMessage",
               "params": {"message": message}}
    reply = httpx.post(AGENT, json=request, headers=headers, timeout=30).json()
    return reply["result"]["message"]["parts"]


if __name__ == "__main__":
    can_draw = "--text-only" not in sys.argv
    if "--basic-only" in sys.argv:
        CAPABILITIES["1.0"]["supportedCatalogIds"] = CAPABILITIES["1.0"]["supportedCatalogIds"][:1]
    context = str(uuid.uuid4())
    for part in send([{"text": "Where is my order A1042?"}],
                     context, can_draw):
        print(json.dumps(part)[:300])
    action = {"version": "1.0", "action": {
        "name": "rate_delivery", "surfaceId": "order_A1042",
        "sourceComponentId": "rate", "timestamp": "2026-12-15T18:30:00Z",
        "context": {"stars": 4}}}
    if can_draw:
        print("--- action")
        for part in send([{"data": action, "mediaType": "application/a2ui+json"}],
                         context):
            print(json.dumps(part)[:300])
