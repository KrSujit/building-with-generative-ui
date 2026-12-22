"""a2ui_preview: a small A2UI 1.0 renderer for notebooks.

It keeps surfaces with the Agent SDK's MessageProcessor, which validates every
message against the catalog, and draws them as plain text or as HTML.
Chapter 17 of "Building with Generative UI" explains how it works.
"""
import html
import json
import re
import warnings
from datetime import datetime, timezone

from a2ui.core.basic_catalog import BasicCatalog
from a2ui.core.processing import MessageProcessor, MessageProcessorOptions
from a2ui.core.resolution.data_context import DataContext
from a2ui.core.validation import STRICT_VALIDATION, ValidationConfig

# While a surface streams in, children may be named before they arrive.
STREAMING = ValidationConfig(allow_dangling_references=True,
                             allow_orphan_components=True, allow_missing_root=True)

CSS = """<meta charset="utf-8">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined">
<style>
.a2 {font-family: system-ui, sans-serif; font-size: 15px; color: #1F2A37; max-width: 560px}
.a2 .card {border: 1px solid #C9CFD6; border-radius: 12px; padding: 14px; margin: 4px}
.a2 .col {display: flex; flex-direction: column; gap: 8px}
.a2 .row {display: flex; flex-direction: row; gap: 8px}
.a2 .btn {border: 1px solid #3D4DB7; border-radius: 8px; padding: 6px 14px;
          background: #fff; color: #3D4DB7; flex: none; width: auto}
.a2 .primary {background: #3D4DB7; color: #fff}
.a2 .borderless {border: none}
.a2 .caption {font-size: 12px; color: #5B6675}
.a2 .tabs span {padding: 4px 10px; color: #5B6675}
.a2 .tabs .on {border-bottom: 2px solid #3D4DB7; color: #1F2A37}
.a2 .missing {border: 1px dashed #C0502B; color: #C0502B; padding: 2px 6px}
.a2 img {width: 100px; height: 100px; object-fit: cover; background: #EEF0F3; border-radius: 6px}
.a2 label {display: block; font-size: 13px; color: #5B6675; margin-bottom: 2px}
.a2 input[type=text], .a2 input[type=password], .a2 textarea {width: 100%; box-sizing: border-box;
          border: 1px solid #C9CFD6; border-radius: 6px; padding: 6px; font: inherit}
.a2 input[type=checkbox], .a2 input[type=radio] {display: inline-block; vertical-align: middle;
          margin: 0 6px 0 0; width: 14px; height: 14px}
.a2 .opt {display: inline-block; margin-right: 14px}
.a2 input[type=text] {height: 34px}
.a2 .err {color: #C0502B; font-size: 13px}
.a2 hr {border: none; border-top: 1px solid #C9CFD6; width: 100%}
</style>"""

FLEX = {"start": "flex-start", "end": "flex-end", "center": "center",
        "stretch": "stretch", "spaceBetween": "space-between",
        "spaceAround": "space-around", "spaceEvenly": "space-evenly"}


def _as_text(value):
    """Converts a resolved value to text the way the specification says."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, float) and value.is_integer():
        return str(int(value))  # JavaScript prints 2.0 as "2"
    if isinstance(value, (dict, list)):
        return json.dumps(value, separators=(",", ":"), ensure_ascii=False)
    return str(value)


def _markdown(text):
    """Turns the simple Markdown that Text supports into HTML."""
    text = html.escape(text)
    m = re.match(r"^(#{1,6}) (.*)$", text)
    if m:
        size = 24 - 2 * len(m.group(1))
        return f"<b style='font-size:{size}px'>{m.group(2)}</b>"
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    return re.sub(r"\*(.+?)\*", r"<i>\1</i>", text)


class Preview:
    """Receives A2UI messages and draws the surfaces they describe."""

    def __init__(self, catalog=None, streaming=False):
        self.catalog = catalog or BasicCatalog("1.0")
        config = STREAMING if streaming else STRICT_VALIDATION
        self.processor = MessageProcessor(
            [self.catalog], options=MessageProcessorOptions(validation_config=config))
        self.sent = []  # the actions the "user" has sent to the agent
        self.metadata = {}  # transport metadata for the last action

    # ---- 1. Receiving messages ------------------------------------------
    def send(self, messages):
        """Accepts one message, a list, a JSON array string or JSON Lines text."""
        if isinstance(messages, str):
            text = messages.strip()
            if text.startswith("["):
                messages = json.loads(text)
            else:
                messages = [json.loads(line) for line in text.splitlines() if line.strip()]
        if isinstance(messages, dict):
            messages = [messages]
        errors = []
        for message in messages:
            errors += self.processor.process_messages_with_errors([message])
        for e in errors:
            print(f"{e['error']['code']}: {e['error']['message']}")
        return errors

    def surface(self, surface_id):
        surface = self.processor.model.get_surface(surface_id)
        if surface is None:
            known = sorted(self.processor.model.surfaces)
            raise KeyError(f"No surface {surface_id!r} has been created. "
                           f"Known surfaces: {known}")
        return surface

    def data(self, surface_id, path="/"):
        return self.surface(surface_id).data_model.get(path)

    # ---- 2. Resolving values --------------------------------------------
    def _raw(self, ctx, value):
        with warnings.catch_warnings():  # a path with no data yet is normal
            warnings.simplefilter("ignore")
            return ctx.resolve_dynamic_value(value)

    def _value(self, ctx, value):
        result = self._raw(ctx, value)
        return "" if result is None else result  # null draws as empty text

    def _failed_checks(self, ctx, props):
        """Evaluates a component's @checks; returns the messages of those that fail."""
        failed = []
        for rule in props.get("@checks", []):
            result = self._raw(ctx, rule["condition"])
            if isinstance(result, dict):  # a ValidationResult
                ok, message = bool(result.get("valid")), result.get("message")
            else:  # a plain value, coerced to a boolean
                ok, message = result is True or str(result).lower() == "true", None
            if not ok:
                # For a function call, the rule's own message overrides the result's;
                # for a binding, the result's message comes first.
                if "@call" in rule["condition"] and rule.get("message"):
                    message = rule["message"]
                failed.append(message or rule.get("message") or "Invalid value")
        return failed

    def _children(self, ctx, children):
        """Yields (child id, data context) for a list of ids or a template."""
        if isinstance(children, list):
            for cid in children:
                yield cid, ctx
        elif isinstance(children, dict):  # template: {"componentId", "path"}
            items = self._value(ctx, {"@path": children["path"]}) or []
            for i in range(len(items)):
                yield children["componentId"], ctx.nested(f"{children['path']}/{i}", i)

    # ---- 3. Walking the tree --------------------------------------------
    def _walk(self, surface, cid, ctx, depth, out):
        """Appends one dict per thing to draw, in order, to out."""
        comp = surface.components_model.get(cid)
        if comp is None:
            out.append({"kind": "missing", "id": cid, "depth": depth})
            return
        p, kind = comp.properties, comp.type
        item = {"kind": kind, "id": cid, "depth": depth, "ctx": ctx,
                "weight": p.get("weight"), "errors": self._failed_checks(ctx, p)}
        v = lambda name, default="": self._value(ctx, p.get(name, default))
        if kind in ("Column", "Row", "List", "Card"):
            item.update(justify=p.get("justify"), align=p.get("align"),
                        horizontal=kind == "Row" or p.get("direction") == "horizontal")
            out.append(dict(item, kind="open", box=kind))
            kids = [(p["child"], ctx)] if kind == "Card" else self._children(ctx, p["children"])
            for child, cctx in kids:
                self._walk(surface, child, cctx, depth + 1, out)
            out.append({"kind": "close", "depth": depth})
        elif kind == "Tabs":  # only the selected tab (the first) is drawn
            out.append(dict(item, titles=[self._value(ctx, t["title"]) for t in p["tabs"]]))
            self._walk(surface, p["tabs"][0]["child"], ctx, depth + 1, out)
        elif kind == "Modal":  # only the trigger shows until it is tapped
            self._walk(surface, p["trigger"], ctx, depth, out)
        elif kind == "Button":
            label = []
            self._walk(surface, p["child"], ctx, 0, label)
            item["text"] = " ".join(str(x.get("text", "")) for x in label)
            item["variant"] = p.get("variant", "default")
            out.append(item)
        elif kind == "Text":
            out.append(dict(item, text=_as_text(v("text")), variant=p.get("variant", "body")))
        elif kind == "Image":
            out.append(dict(item, url=v("url"), alt=v("description")))
        elif kind == "Icon":
            out.append(dict(item, name=v("name")))
        elif kind == "CheckBox":
            checked = bool(v("value", False))
            out.append(dict(item, checked=checked, label=_as_text(v("label")),
                            text=("[x] " if checked else "[ ] ") + _as_text(v("label"))))
        elif kind == "ChoicePicker":
            chosen = v("value", []) or []
            opts = [(_as_text(self._value(ctx, o["label"])), o["value"] in chosen)
                    for o in p.get("options", [])]
            out.append(dict(item, label=_as_text(v("label", "Choose")), options=opts,
                            multiple=p.get("variant") == "multipleSelection",
                            text=f"{_as_text(v('label', 'Choose'))}: " + "  ".join(
                                ("(*) " if on else "( ) ") + lab for lab, on in opts)))
        elif kind in ("TextField", "DateTimeInput", "Slider"):
            out.append(dict(item, label=_as_text(v("label", kind)), value=_as_text(v("value")),
                            variant=p.get("variant"), max=p.get("max", 100),
                            text=f"{_as_text(v('label', kind))}: {_as_text(v('value'))}"))
        else:  # Divider, Video, AudioPlayer, and anything else
            out.append(item)

    def _items(self, surface_id):
        surface = self.surface(surface_id)
        if not surface.components_model.has("root"):
            return [{"kind": "missing", "id": "root", "depth": 0}]
        out = []
        self._walk(surface, "root", DataContext(surface), 0, out)
        return out

    # ---- 4. Drawing ------------------------------------------------------
    def text(self, surface_id):
        """Draws a surface as indented plain text."""
        lines = []
        for it in self._items(surface_id):
            pad, k = "  " * it["depth"], it["kind"]
            if k == "open":
                lines.append(pad + it["box"])
            elif k == "missing":
                lines.append(f"{pad}<waiting for '{it['id']}'>")
            elif k == "Button":
                lines.append(f"{pad}[ {it['text']} ]" + ("*" if it["variant"] == "primary" else "")
                             + (" (disabled)" if it["errors"] else ""))
            elif k == "Tabs":
                lines.append(pad + "Tabs: " + " | ".join(
                    f"[{t}]" if i == 0 else str(t) for i, t in enumerate(it["titles"])))
            elif k == "Image":
                lines.append(f"{pad}[image: {it['alt'] or it['url']}]")
            elif k == "Icon":
                lines.append(f"{pad}[icon: {it['name']}]")
            elif k == "Divider":
                lines.append(pad + "-" * 20)
            elif "text" in it:
                lines.append(pad + it["text"])
                lines += [f"{pad}  ! {e}" for e in it.get("errors", [])]
            elif k != "close":
                lines.append(f"{pad}[{k}]")
        return "\n".join(lines)

    def html(self, surface_id):
        """Draws a surface as HTML, for Colab and Jupyter."""
        parts = []
        for it in self._items(surface_id):
            k = it["kind"]
            style = f"flex:{it['weight']};" if it.get("weight") else ""
            if k == "open":
                cls = "card" if it["box"] == "Card" else ("row" if it["horizontal"] else "col")
                style += f"justify-content:{FLEX.get(it['justify'], 'flex-start')};"
                style += f"align-items:{FLEX.get(it['align'], 'stretch')};"
                parts.append(f"<div class='{cls}' style='{style}'>")
            elif k == "close":
                parts.append("</div>")
            elif k == "missing":
                parts.append(f"<span class='missing'>waiting for {html.escape(it['id'])}</span>")
            elif k == "Button":
                off = " disabled style='opacity:.45'" if it["errors"] else ""
                parts.append(f"<button class='btn {it['variant']}'{off} style='{style}'>"
                             f"{html.escape(it['text'])}</button>")
            elif k == "Text":
                cls = "caption" if it["variant"] == "caption" else ""
                parts.append(f"<div class='{cls}' style='{style}'>{_markdown(it['text'])}</div>")
            elif k == "Image":
                parts.append(f"<img src='{html.escape(str(it['url']))}' "
                             f"alt='{html.escape(str(it['alt']))}'>")
            elif k == "Icon":
                name = re.sub(r"([A-Z])", r"_\1", str(it["name"])).lower()
                parts.append(f"<span class='material-symbols-outlined'>{name}</span>")
            elif k == "Tabs":
                heads = "".join(f"<span class='{'on' if i == 0 else ''}'>{html.escape(str(t))}</span>"
                                for i, t in enumerate(it["titles"]))
                parts.append(f"<div class='row tabs'>{heads}</div>")
            elif k == "Divider":
                parts.append("<hr>")
            elif k in ("TextField", "DateTimeInput", "Slider"):
                val = html.escape(it["value"])
                if k == "Slider":
                    field = f"<input type='range' max='{it['max']}' value='{val}'>"
                elif k == "DateTimeInput":
                    field = f"<input type='text' value='{val}' placeholder='YYYY-MM-DD'>"
                elif it["variant"] == "longText":
                    field = f"<textarea rows='2'>{val}</textarea>"
                else:
                    kind = "password" if it["variant"] == "obscured" else "text"
                    field = f"<input type='{kind}' value='{val}'>"
                parts.append(f"<div style='{style}'><label>{html.escape(it['label'])}</label>{field}</div>")
            elif k == "CheckBox":
                on = " checked" if it["checked"] else ""
                parts.append(f"<div><span class='opt'><input type='checkbox'{on}>"
                             f"{html.escape(it['label'])}</span></div>")
            elif k == "ChoicePicker":
                kind = "checkbox" if it["multiple"] else "radio"
                opts = "".join(f"<span class='opt'><input type='{kind}'{' checked' if on else ''}>"
                               f"{html.escape(lab)}</span>" for lab, on in it["options"])
                parts.append(f"<div><label>{html.escape(it['label'])}</label>{opts}</div>")
            else:
                parts.append(f"<div style='{style}'>{html.escape(it.get('text', '[' + k + ']'))}</div>")
            if it.get("errors") and k != "Button":
                parts.append("".join(f"<div class='err'>{html.escape(e)}</div>" for e in it["errors"]))
        return CSS + "<div class='a2'>" + "".join(parts) + "</div>"

    def show(self, surface_id):
        """Displays the surface as HTML in a notebook, or as text elsewhere."""
        try:
            from IPython.display import HTML, display
            display(HTML(self.html(surface_id)))
        except ImportError:
            print(self.text(surface_id))

    # ---- 5. Acting as the user -------------------------------------------
    def enter(self, surface_id, path, value):
        """Simulates the user typing or picking: a two-way binding write."""
        self.surface(surface_id).data_model.set(path, value)

    def click(self, surface_id, button_id):
        """Simulates a tap on a button and returns the action message it sends."""
        drawn = [it for it in self._items(surface_id)
                 if it["kind"] == "Button" and it["id"] == button_id]
        if not drawn:
            raise KeyError(f"No button '{button_id}' is drawn on '{surface_id}'")
        ctx = drawn[0]["ctx"]
        if drawn[0]["errors"]:
            print(f"'{button_id}' is disabled: " + "; ".join(drawn[0]["errors"]))
            return None
        props = self.surface(surface_id).components_model.get(button_id).properties
        if "functionCall" in props["action"]:  # a local action: runs on the client
            call = props["action"]["functionCall"]
            args = {k: self._raw(ctx, x) for k, x in call.get("args", {}).items()}
            print(f"Runs {call['@call']}({args}) on the client; nothing is sent to the agent.")
            return None
        event = props["action"]["event"]
        action = {"name": event["name"], "surfaceId": surface_id,
                  "sourceComponentId": button_id,
                  "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                  "context": {k: self._raw(ctx, x) for k, x in event.get("context", {}).items()}}
        if "userMessage" in event:
            action["userMessage"] = self._value(ctx, event["userMessage"])
        message = {"version": "1.0", "action": action}
        # With sendDataModel, the transport carries the data model beside the action.
        self.metadata = {}
        if self.surface(surface_id).send_data_model:
            self.metadata = {"a2uiRendererDataModel": self.processor.get_renderer_data_model()}
        self.sent.append(message)
        return message
