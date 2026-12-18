"""Talks to the ShopHelp A2A agent with plain JSON-RPC (Chapter 21)."""

import json
import sys
import uuid

import httpx

AGENT = "http://localhost:10002/"
A2UI_EXTENSION = "https://a2ui.org/a2a-extension/a2ui/v1.0"
CAPABILITIES = {"1.0": {"supportedCatalogIds": [
    "https://a2ui.org/specification/v1_0/catalogs/basic/catalog.json",
    "https://shophelp.example/catalogs/v1/catalog.json"]}}


def send(parts, context_id, can_draw=True):
    message = {"role": "user", "messageId": str(uuid.uuid4()),
               "contextId": context_id, "parts": parts}
    headers = {}
    if can_draw:
        message["metadata"] = {"a2uiRendererCapabilities": CAPABILITIES}
        headers["X-A2A-Extensions"] = A2UI_EXTENSION
    request = {"jsonrpc": "2.0", "id": 1, "method": "message/send",
               "params": {"message": message}}
    reply = httpx.post(AGENT, json=request, headers=headers, timeout=30).json()
    return reply["result"]["parts"]


if __name__ == "__main__":
    can_draw = "--text-only" not in sys.argv
    if "--basic-only" in sys.argv:
        CAPABILITIES["1.0"]["supportedCatalogIds"] = CAPABILITIES["1.0"]["supportedCatalogIds"][:1]
    context = str(uuid.uuid4())
    for part in send([{"kind": "text", "text": "Where is my order A1042?"}],
                     context, can_draw):
        print(json.dumps(part)[:300])
    action = {"version": "1.0", "action": {
        "name": "rate_delivery", "surfaceId": "order_A1042",
        "sourceComponentId": "rate", "timestamp": "2026-12-15T18:30:00Z",
        "context": {"stars": 4}}}
    if can_draw:
        print("--- action")
        for part in send([{"kind": "data", "data": action,
                           "metadata": {"mimeType": "application/a2ui+json"}}], context):
            print(json.dumps(part)[:300])
