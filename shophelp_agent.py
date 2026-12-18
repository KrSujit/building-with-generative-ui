"""ShopHelp: the book's example support agent (Chapters 14 to 16).

The agent turns a user's message into conversational text plus A2UI
messages. It works with any "model" object that has one method:

    model.reply(system_prompt, history) -> str

`ScriptedModel` returns replies you write by hand, so every listing in the
book runs without an API key. `GeminiModel` calls Google's Gemini API and
needs the GEMINI_API_KEY environment variable.
"""

from __future__ import annotations

import json
import os
from contextlib import contextmanager

from a2ui.core.basic_catalog import BasicCatalog
from a2ui.parser import A2uiPart, TextPart, to_message_dicts
from a2ui.processor import A2uiGenerator, CatalogConfig

ROLE = """You are ShopHelp, the support assistant of an online clothes shop.
Answer briefly and politely. When the user asks about an order, show it
in a card with the order number, the status and a "Track parcel" button
whose action is Event("track_order", {orderId: ...}).
Use the surface id order_<order number>, for example order_A1042.
"""

MAX_REPAIRS = 2


# ---------------------------------------------------------------- models
class ScriptedModel:
    """A stand-in for a language model: it returns prepared replies in order."""

    def __init__(self, replies):
        self.replies = list(replies)
        self.calls = []                      # what the agent sent, for inspection

    def reply(self, system_prompt, history):
        self.calls.append(history[-1]["text"])
        return self.replies.pop(0)


class GeminiModel:
    """Calls Gemini through the google-genai package (needs GEMINI_API_KEY)."""

    def __init__(self, model=None):
        from google import genai
        self.client = genai.Client()         # reads GEMINI_API_KEY
        self.model = model or os.environ.get("GEMINI_MODEL", "gemini-flash-latest")

    def reply(self, system_prompt, history):
        from google.genai import types
        contents = [
            types.Content(role=turn["role"], parts=[types.Part(text=turn["text"])])
            for turn in history
        ]
        response = self.client.models.generate_content(
            model=self.model,
            contents=contents,
            config=types.GenerateContentConfig(system_instruction=system_prompt),
        )
        return response.text or ""


# ---------------------------------------------------------------- agent
def make_processor(catalogs=None, format_factory=None):
    """Builds a request processor for a renderer that has the basic catalog."""
    configs = [CatalogConfig(c) for c in (catalogs or [BasicCatalog("1.0")])]
    generator = A2uiGenerator(configs, inference_format_factory=format_factory)
    ids = [c.transformed_catalog.catalog_id for c in configs]
    return generator.create_processor({"1.0": {"supportedCatalogIds": ids}})


class ShopHelpAgent:
    def __init__(self, model, processor=None, expander=None):
        self.model = model
        self.processor = processor or make_processor()
        self.expander = expander             # a MacroExpander (Chapter 16) or None
        self.state = self.processor.create_state()
        self.system_prompt = ROLE + "\n\n" + self.processor.prompt_snippet
        self.history = []

    def respond(self, user_text):
        """Returns (text, messages): what to show in the chat, what to render."""
        self.history.append({"role": "user", "text": user_text})
        for attempt in range(MAX_REPAIRS + 1):
            raw = self.model.reply(self.system_prompt, self.history)
            try:
                with self._transaction():        # all or nothing
                    parts = self.processor.parse_response(raw, state=self.state)
                    result = self._split(parts)
            except Exception as error:           # the reply broke a rule
                print(f"attempt {attempt + 1} rejected: {error}")
                self.history.append({"role": "model", "text": raw})
                self.history.append({"role": "user", "text": (
                    "Your last reply could not be shown: " + str(error) +
                    "\nPlease send the whole reply again, corrected.")})
                continue
            self.history.append({"role": "model", "text": raw})
            return result
        return "Sorry, I could not build that view. Please try again.", []

    @contextmanager
    def _transaction(self):
        """Undoes changes to the state (and the expander) if the block fails."""
        with self.state.transaction():
            if self.expander is None:
                yield
            else:
                with self.expander.transaction():
                    yield

    def _split(self, parts):
        text, models = [], []
        for part in parts:
            if isinstance(part, TextPart):
                text.append(part.text)
            elif isinstance(part, A2uiPart):
                models.extend(part.a2ui)
        if self.expander is not None:
            models = self.expander.transform_to_transport(models)
        return "\n".join(text).strip(), to_message_dicts(models)

    def on_action(self, action):
        """Handles an action message from the renderer."""
        event = action["action"]
        if event["name"] == "track_order":   # no model needed
            order_id = event["context"]["orderId"]
            return f"Tracking order {order_id}.", [{
                "version": "1.0",
                "updateDataModel": {"surfaceId": event["surfaceId"],
                                    "path": "/order/status",
                                    "value": "Out for delivery"}}]
        # Anything else goes to the model, described in words.
        return self.respond(
            f"[The user used '{event['name']}' with {json.dumps(event['context'])}]")

    def on_error(self, error):
        """Handles an error message from the renderer (Chapter 25)."""
        err = error["error"]
        sid = err.get("surfaceId")
        if err["code"] == "INTEGRITY_ERROR" and sid and "not found" in err["message"]:
            # The client has lost a surface we thought it had (a reload, a
            # restart): forget it, so the next reply creates it again.
            self.state.apply([{"version": "1.0", "deleteSurface": {"surfaceId": sid}}])
            return self.respond(
                f"[The user's screen no longer shows {sid}. Draw it again in full.]")
        return self.respond(f"[The renderer reported an error: {json.dumps(err)}]")
