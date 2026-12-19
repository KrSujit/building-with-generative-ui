"""ShopHelp as an A2A agent with the A2UI extension (Chapter 21).

    python shophelp_a2a.py      # serves http://localhost:10002 (--port N to change)
"""

import re
import sys

import uvicorn
from a2a.helpers import new_message, new_text_message
from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.routes import create_agent_card_routes, create_jsonrpc_routes
from a2a.server.tasks import InMemoryTaskStore
from a2a.types import AgentCapabilities, AgentCard, AgentInterface, AgentSkill
from starlette.applications import Starlette
from a2ui.a2a import (get_a2ui_agent_extension, get_a2ui_messages,
                      renderer_capabilities_from_message, to_a2a_parts,
                      try_activate_a2ui_extension)

from shophelp_catalog import BASIC_ID, SHOPHELP_ID, GENERATOR

PORT = int(sys.argv[sys.argv.index("--port") + 1]) if "--port" in sys.argv else 10002

AGENT_CARD = AgentCard(
    name="ShopHelp",
    description="Answers questions about orders at an online shop.",
    supported_interfaces=[AgentInterface(protocol_binding="JSONRPC",
                                         protocol_version="1.0",
                                         url=f"http://localhost:{PORT}/")],
    version="1.0.0",
    default_input_modes=["text"],
    default_output_modes=["text"],
    capabilities=AgentCapabilities(
        streaming=True,
        extensions=[get_a2ui_agent_extension(
            version="1.0", supported_catalog_ids=[BASIC_ID, SHOPHELP_ID])],
    ),
    skills=[AgentSkill(id="orders", name="Order help",
                       description="Where is my order, returns, delivery ratings.",
                       tags=["orders"])],
)


def demo_reply(text):
    """Stands in for the model, as DemoModel did in Chapter 18."""
    match = re.search(r"\b([A-Z]\d{4})\b", text.upper())
    if not match:
        return "I can help with your orders. Try: Where is my order A1042?"
    order_id = match.group(1)
    return (f"Here is where order {order_id} is.\n<a2ui>\n"
            f'surface("order_{order_id}")\n'
            "$/order = {stage: 2}\n"
            "root = Card(body)\n"
            "body = Column([title, progress])\n"
            f'title = Text("### Order {order_id}")\n'
            'progress = DeliveryProgress(["Ordered", "Shipped", "Out for delivery", '
            '"Delivered"], $/order/stage)\n</a2ui>')


class ShopHelpExecutor(AgentExecutor):
    def __init__(self):
        self.states = {}   # A2A context id -> RendererState

    async def execute(self, context: RequestContext, event_queue: EventQueue):
        version = try_activate_a2ui_extension(context, AGENT_CARD)
        caps = renderer_capabilities_from_message(context.message) if version else None

        actions = [m["action"] for m in get_a2ui_messages(context.message) if "action" in m]
        if actions:
            text = f"Thanks, I have noted '{actions[0]['name']}'."
        else:
            text = demo_reply(context.get_user_input())

        if caps is None:                      # this client cannot draw: words only
            words = re.sub(r"<a2ui>.*?</a2ui>", "", text, flags=re.S).strip()
            await event_queue.enqueue_event(
                new_text_message(words, context_id=context.context_id))
            return

        processor = GENERATOR.create_processor(caps)
        state = self.states.setdefault(context.context_id, processor.create_state())
        try:
            parts = processor.parse_response(text, state=state)
        except Exception as error:            # a real agent would repair (Chapter 14)
            print("Rejected:", error)
            words = re.sub(r"<a2ui>.*?</a2ui>", "", text, flags=re.S).strip()
            await event_queue.enqueue_event(
                new_text_message(words, context_id=context.context_id))
            return
        await event_queue.enqueue_event(new_message(
            to_a2a_parts(parts, version), context_id=context.context_id))

    async def cancel(self, context, event_queue):
        raise NotImplementedError


if __name__ == "__main__":
    handler = DefaultRequestHandler(agent_executor=ShopHelpExecutor(),
                                    task_store=InMemoryTaskStore(),
                                    agent_card=AGENT_CARD)
    app = Starlette(routes=create_agent_card_routes(AGENT_CARD)
                    + create_jsonrpc_routes(handler, rpc_url="/"))
    uvicorn.run(app, host="localhost", port=PORT)
