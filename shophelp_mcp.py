"""ShopHelp as an MCP server that serves A2UI (Chapter 22).

One layout template (a2ui://order-card), one model-facing tool
(track_order) and the reserved app-only tool a2ui_action.

Run over stdio (how desktop hosts start it):
    python shophelp_mcp.py
Needs: pip install "mcp>=1.20,<2" a2ui-agent-sdk
"""
import asyncio
import json
from typing import Any

import mcp.server.stdio
from mcp import types
from mcp.server.lowlevel import NotificationOptions, Server
from mcp.server.lowlevel.helper_types import ReadResourceContents
from mcp.server.models import InitializationOptions

from a2ui.core.basic_catalog import BasicCatalog
from a2ui.utils import validate_payload

A2UI_MIME = "application/a2ui+json"
CARD_URI = "a2ui://order-card"
BASIC = "https://a2ui.org/specification/v1_0/catalogs/basic/catalog.json"

ORDERS = {
    "A1042": {"item": "Trail running shoes", "status": "Out for delivery",
              "eta": "Arriving today before 6 pm"},
    "A1043": {"item": "Rain jacket", "status": "Shipped",
              "eta": "Arriving Thursday"},
}

# --- 1. The layout template: shape only, every value is a path ----------
ORDER_CARD = [
    {"version": "1.0",
     "createSurface": {"surfaceId": "order_card", "catalogId": BASIC}},
    {"version": "1.0",
     "updateComponents": {"surfaceId": "order_card", "components": [
         {"id": "root", "component": "Card", "child": "body"},
         {"id": "body", "component": "Column",
          "children": ["title", "item", "status", "eta", "cancel"]},
         {"id": "title", "component": "Text",
          "text": {"@path": "/headline"}},
         {"id": "item", "component": "Text", "text": {"@path": "/item"}},
         {"id": "status", "component": "Text",
          "text": {"@path": "/status"}},
         {"id": "eta", "component": "Text", "text": {"@path": "/eta"},
          "variant": "caption"},
         {"id": "cancel", "component": "Button", "child": "cancel_label",
          "action": {"event": {"name": "cancel_order",
                               "context": {"orderId": {"@path": "/orderId"}}}}},
         {"id": "cancel_label", "component": "Text",
          "text": "Cancel order"},
     ]}},
]

# Check the template once, at start-up, the way a renderer would.
validate_payload([BasicCatalog("1.0")], ORDER_CARD)

LINK = {"resourceUri": CARD_URI, "mimeType": A2UI_MIME}
app = Server("shophelp")


@app.list_resources()
async def list_resources() -> list[types.Resource]:
    return [types.Resource(uri=CARD_URI, name="order_card",
                           title="Order card", mimeType=A2UI_MIME,
                           description="Order card bound to /headline, "
                           "/item, /status, /eta and /orderId.")]


@app.read_resource()
async def read_resource(uri) -> list[ReadResourceContents]:
    if str(uri) == CARD_URI:
        return [ReadResourceContents(content=json.dumps(ORDER_CARD),
                                     mime_type=A2UI_MIME)]
    raise ValueError(f"Unknown resource: {uri}")


# --- 2. Tools: one for the model, one reserved for the surface ------------
@app.list_tools()
async def list_tools() -> list[types.Tool]:
    return [
        types.Tool(
            name="track_order",
            description="Look up a ShopHelp order and show its status.",
            inputSchema={"type": "object",
                         "properties": {"order_id": {"type": "string"}},
                         "required": ["order_id"]},
            _meta={"org.a2ui/ui": LINK, "ui": LINK}),
        types.Tool(
            name="a2ui_action",
            description="Receives button presses from ShopHelp surfaces.",
            inputSchema={"type": "object",
                         "properties": {
                             "name": {"type": "string"},
                             "surfaceId": {"type": "string"},
                             "sourceComponentId": {"type": "string"},
                             "timestamp": {"type": "string"},
                             "context": {"type": "object"},
                             "userMessage": {"type": "string"},
                             "metadata": {"type": "object"}},
                         "required": ["name", "surfaceId",
                                      "sourceComponentId", "timestamp",
                                      "context"]},
            _meta={"org.a2ui/ui": {"visibility": ["app"]},
                   "ui": {"visibility": ["app"]}}),
    ]


def ui_result(summary: str, messages: list) -> types.CallToolResult:
    """Words for every host, A2UI messages for hosts that can draw."""
    validate_payload([BasicCatalog("1.0")], ORDER_CARD + messages)
    return types.CallToolResult(
        content=[
            types.TextContent(type="text", text=summary),
            types.EmbeddedResource(
                type="resource",
                resource=types.TextResourceContents(
                    uri=f"{CARD_URI}/data", mimeType=A2UI_MIME,
                    text=json.dumps(messages)),
                annotations=types.Annotations(audience=["user"])),
        ],
        _meta={"org.a2ui/ui": LINK, "ui": LINK})


def order_data(order_id: str, order: dict, status: str) -> list:
    return [{"version": "1.0", "updateDataModel": {
        "surfaceId": "order_card", "path": "/",
        "value": {"orderId": order_id,
                  "headline": f"### Order {order_id}",
                  "item": order["item"], "status": status,
                  "eta": order["eta"]}}}]


@app.call_tool()
async def call_tool(name: str, arguments: dict[str, Any]):
    if name == "track_order":
        oid = arguments["order_id"].strip().upper()
        order = ORDERS.get(oid)
        if order is None:
            return types.CallToolResult(
                content=[types.TextContent(
                    type="text", text=f"I can't find order {oid}.")],
                isError=True)
        return ui_result(
            f"Order {oid} ({order['item']}): {order['status']}. "
            f"{order['eta']}.",
            order_data(oid, order, order["status"]))

    if name == "a2ui_action":
        if arguments["name"] != "cancel_order":
            raise ValueError(f"Unknown action {arguments['name']}")
        oid = arguments["context"]["orderId"]
        order = ORDERS[oid]
        order["status"] = "Cancelled"
        order["eta"] = "Refund within 5 working days"
        return ui_result(f"Order {oid} is cancelled.",
                         order_data(oid, order, "Cancelled"))

    raise ValueError(f"Unknown tool: {name}")


async def main():
    async with mcp.server.stdio.stdio_server() as (read, write):
        await app.run(read, write, InitializationOptions(
            server_name="shophelp", server_version="1.0.0",
            capabilities=app.get_capabilities(
                notification_options=NotificationOptions(),
                experimental_capabilities={})))


if __name__ == "__main__":
    asyncio.run(main())
