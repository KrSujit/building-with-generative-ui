"""Security checks for ShopHelp (Chapter 23).

Two gates that sit outside the model:
  check_outgoing  - before A2UI messages leave the agent
  authorize_action - before an action from a client changes anything
"""
import json
import re
from urllib.parse import urlparse

from markdown_it import MarkdownIt

ALLOWED_HOSTS = {"shophelp.example", "img.shophelp.example"}
URL_PROPS = {"url", "posterUrl"}           # Image, Video, AudioPlayer
UNSAFE = re.compile(r"[\\\s\x00-\x1f\x7f]")  # backslash, spaces, control chars
MARKDOWN = MarkdownIt("commonmark")         # the parser the web client uses
MAX_MESSAGE_BYTES = 64_000


def _host_ok(url: str) -> bool:
    if UNSAFE.search(url):     # browsers and urlparse read these differently
        return False
    parts = urlparse(url)
    return (parts.scheme == "https" and parts.hostname in ALLOWED_HOSTS
            and parts.username is None and parts.password is None)


def _markdown_urls(text: str) -> list:
    """Every link and image address a Markdown renderer would produce."""
    found = []
    for block in MARKDOWN.parse(text):
        for token in block.children or []:
            if token.type == "link_open":
                found.append(("markdown link", token.attrGet("href")))
            elif token.type == "image":
                found.append(("markdown image", token.attrGet("src")))
    return found


def _walk(value, found):
    """Collect every literal URL in a component, however deeply nested."""
    if isinstance(value, dict):
        if value.get("@call") == "openUrl":
            url = value.get("args", {}).get("url")
            if isinstance(url, str):
                found.append(("openUrl", url))
            return
        for key, inner in value.items():
            if key in URL_PROPS and isinstance(inner, str):
                found.append((key, inner))
            else:
                _walk(inner, found)
    elif isinstance(value, list):
        for inner in value:
            _walk(inner, found)
    elif isinstance(value, str):
        found += _markdown_urls(value)


def check_outgoing(messages: list) -> list[str]:
    """Return a list of problems; an empty list means the messages may go."""
    problems = []
    if len(json.dumps(messages)) > MAX_MESSAGE_BYTES:
        problems.append("reply is too large")
    for message in messages:
        body = message.get("createSurface") or message.get("updateComponents") or {}
        found = []
        _walk(body.get("components", []), found)
        _walk(message.get("updateDataModel", {}).get("value"), found)
        _walk(body.get("dataModel"), found)
        for where, url in found:
            if not _host_ok(url):
                problems.append(f"{where} points outside ShopHelp: {url}")
    return problems


ACTIONS = {"cancel_order": {"orderId"}, "rate_delivery": {"stars"},
           "track_order": {"orderId"}}


def authorize_action(user_id: str, action: dict, orders: dict) -> str | None:
    """Return a reason to refuse the action, or None if it may run."""
    name = action.get("name")
    if name not in ACTIONS:
        return f"unknown action {name!r}"
    context = action.get("context") or {}
    if not isinstance(context, dict):
        return "context is not an object"
    extra = set(context) - ACTIONS[name]
    if extra:
        return f"unexpected context keys {sorted(extra)}"
    missing = ACTIONS[name] - set(context)
    if missing:
        return f"missing context keys {sorted(missing)}"
    if "orderId" in context:
        order_id = context["orderId"]
        if not isinstance(order_id, str):
            return "orderId is not a string"
        order = orders.get(order_id)
        if order is None or order["owner"] != user_id:
            return f"order {order_id} does not belong to this user"
    return None
