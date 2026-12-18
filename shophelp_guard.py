"""Security checks for ShopHelp (Chapter 23).

Two gates that sit outside the model:
  check_outgoing  - before A2UI messages leave the agent
  authorize_action - before an action from a client changes anything
"""
import json
import re
from urllib.parse import urlparse

ALLOWED_HOSTS = {"shophelp.example", "img.shophelp.example"}
URL_PROPS = {"url", "posterUrl"}         # Image, Video, AudioPlayer
MD_LINK = re.compile(r"\]\(([^)\s]+)")   # [text](url) inside Markdown
MAX_MESSAGE_BYTES = 64_000


def _host_ok(url: str) -> bool:
    parts = urlparse(url)
    return parts.scheme == "https" and parts.hostname in ALLOWED_HOSTS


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
        found += [("markdown link", u) for u in MD_LINK.findall(value)]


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
