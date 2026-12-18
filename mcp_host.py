"""A tiny MCP host that draws A2UI (Chapter 22).

Starts shophelp_mcp.py over stdio, calls its tools the way a chat host
would, follows the hydration steps of the A2UI MCP extension and draws
the surface with a2ui_preview.Preview.

    python mcp_host.py            # A2UI-capable host
    python mcp_host.py --text     # a host that only understands text
"""
import asyncio
import json
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from a2ui_preview import Preview

A2UI_MIME = "application/a2ui+json"


def ui_meta(meta):
    """The A2UI linkage: the vendor key first, the legacy 'ui' key second."""
    meta = meta or {}
    return meta.get("org.a2ui/ui") or meta.get("ui") or {}


def template_uris(result, tool):
    """Step 1: which a2ui:// templates does this result need?"""
    uris = ui_meta(result.meta).get("resourceUri")
    if uris is None:                       # the result says nothing:
        uris = ui_meta(tool.meta).get("resourceUri")   # use the tool's
    if isinstance(uris, str):
        uris = [uris]
    return [u for u in (uris or []) if u.startswith("a2ui://")]


class A2uiHost:
    def __init__(self, session):
        self.session = session
        self.preview = Preview()
        self.cache = {}       # uri -> template messages
        self.applied = {}     # surfaceId -> template it was built from
        self.tools = {}

    async def model_tools(self):
        """The tools a language model may see: not the app-only ones."""
        listed = (await self.session.list_tools()).tools
        self.tools = {t.name: t for t in listed}
        return [t.name for t in listed
                if "model" in ui_meta(t.meta).get("visibility",
                                                  ["model", "app"])]

    async def call(self, name, arguments):
        result = await self.session.call_tool(name, arguments)
        words = " ".join(c.text for c in result.content if c.type == "text")
        if result.is_error:                   # failed calls draw nothing
            return words
        for uri in template_uris(result, self.tools[name]):
            if uri not in self.cache:        # Step 2: read once, then cache
                print(f"  (reading {uri})")
                read = await self.session.read_resource(uri)
                self.cache[uri] = json.loads(read.contents[0].text)
            self.apply_template(uri)         # Step 3
        for c in result.content:             # Step 4: the per-call data
            if c.type == "resource" and c.resource.mime_type == A2UI_MIME:
                self.preview.send(json.loads(c.resource.text))
        return words

    def apply_template(self, uri):
        """Build a surface from a template unless it is already live."""
        messages = self.cache[uri]
        sid = messages[0]["createSurface"]["surfaceId"]
        if self.applied.get(sid) == messages:
            return                           # same template: keep state
        self.preview.send(messages)
        self.applied[sid] = messages

    async def press(self, surface_id, button_id):
        """A tap becomes a call to the owning server's a2ui_action tool."""
        action = self.preview.click(surface_id, button_id)["action"]
        return await self.call("a2ui_action", action)


async def main(text_only=False):
    server = StdioServerParameters(command=sys.executable,
                                   args=["shophelp_mcp.py"])
    async with stdio_client(server) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            host = A2uiHost(session)
            print("Tools the model sees:", await host.model_tools())

            if text_only:
                result = await session.call_tool("track_order",
                                                 {"order_id": "A1042"})
                for c in result.content:
                    if c.type == "text":
                        print("Text-only host shows:", c.text)
                return

            print("track_order ->", await host.call(
                "track_order", {"order_id": "a1042"}))
            print(host.preview.text("order_card"))
            print("Tap 'Cancel order' ->", await host.press(
                "order_card", "cancel"))
            print(host.preview.text("order_card"))
            print("track_order A1043 ->", await host.call(
                "track_order", {"order_id": "A1043"}))
            print(host.preview.text("order_card"))
            print("track_order A9999 ->", await host.call(
                "track_order", {"order_id": "A9999"}))


if __name__ == "__main__":
    asyncio.run(main(text_only="--text" in sys.argv))
