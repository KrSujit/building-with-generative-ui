"""Checks for A2UI messages that validation does not make (Chapter 25).

unresolved_paths - absolute bindings that point at nothing in the data model
structure        - the shape of a surface, for comparing runs
similarity       - how alike two shapes are, from 0 to 1
"""
from difflib import SequenceMatcher


def _surfaces(messages):
    """Collect components and data model per surface from a message list."""
    out = {}
    for m in messages:
        for kind in ("createSurface", "updateComponents", "updateDataModel"):
            body = m.get(kind)
            if body is None:
                continue
            s = out.setdefault(body["surfaceId"], {"components": {}, "data": {}})
            for c in body.get("components", []):
                s["components"][c["id"]] = c
            if kind == "createSurface" and "dataModel" in body:
                s["data"] = body["dataModel"]
            if kind == "updateDataModel":
                s["data"] = _set(s["data"], body.get("path", "/"), body.get("value"))
    return out


def _steps(path):
    return [p.replace("~1", "/").replace("~0", "~")
            for p in path.strip("/").split("/") if p != ""]


def _get(data, path):
    for step in _steps(path):
        if isinstance(data, list) and step.isdigit() and int(step) < len(data):
            data = data[int(step)]
        elif isinstance(data, dict) and step in data:
            data = data[step]
        else:
            raise KeyError(path)
    return data


def _set(data, path, value):
    steps = _steps(path)
    if not steps:
        return value
    node = data
    for step in steps[:-1]:
        node = node.setdefault(step, {})
    node[steps[-1]] = value
    return data


def _bindings(value, found):
    if isinstance(value, dict):
        if isinstance(value.get("@path"), str):
            found.append(value["@path"])
        for inner in value.values():
            _bindings(inner, found)
    elif isinstance(value, list):
        for inner in value:
            _bindings(inner, found)


def unresolved_paths(messages):
    """List 'surface component -> /path' for absolute paths with no data."""
    problems = []
    for sid, s in _surfaces(messages).items():
        # An input's "value" may start empty: the user fills it in.
        inputs = {c["value"]["@path"] for c in s["components"].values()
                  if isinstance(c.get("value"), dict) and "@path" in c["value"]}
        for cid, c in s["components"].items():
            found = []
            _bindings(c, found)
            for path in dict.fromkeys(found):
                if not path.startswith("/") or path in inputs:
                    continue          # relative paths belong to templates
                try:
                    _get(s["data"], path)
                except KeyError:
                    problems.append(f"{sid} {cid} -> {path}")
    return problems


def structure(messages, surface_id=None):
    """Component types in drawing order, starting from the root."""
    surfaces = _surfaces(messages)
    if not surfaces:
        return []
    s = surfaces[surface_id or next(iter(surfaces))]["components"]
    order, todo = [], ["root"]
    while todo:
        c = s.get(todo.pop(0))
        if c is None:
            continue
        order.append(c["component"])
        kids = [c[k] for k in ("child", "content", "trigger") if isinstance(c.get(k), str)]
        if isinstance(c.get("children"), list):
            kids += c["children"]
        elif isinstance(c.get("children"), dict):        # a template
            kids.append(c["children"]["componentId"])
        todo = kids + todo
    return order


def similarity(a, b):
    return SequenceMatcher(None, a, b).ratio()
