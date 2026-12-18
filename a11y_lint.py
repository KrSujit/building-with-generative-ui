"""An accessibility lint for A2UI messages (Chapter 24).

Finds problems a schema cannot: buttons with no name, inputs with no
label, images that are neither described nor hidden, skipped heading
levels and noisy live regions. Returns plain-language findings that can
be shown to a developer or fed back to a model.
"""
import re

INPUTS = {"ChoicePicker", "Slider", "DateTimeInput"}  # label is optional here
HEADING = re.compile(r"^(#{1,6})\s")


def _a11y(c):
    return c.get("@accessibility", {})


def _has_text(cid, comps, seen=()):
    """Does this component, or anything inside it, show some text?"""
    c = comps.get(cid)
    if c is None or cid in seen:
        return False
    if c["component"] == "Text" or _a11y(c).get("label"):
        return True
    kids = [c[k] for k in ("child", "content") if isinstance(c.get(k), str)]
    kids += c.get("children", []) if isinstance(c.get("children"), list) else []
    return any(_has_text(k, comps, seen + (cid,)) for k in kids)


def lint(messages: list) -> list[str]:
    comps = {}
    for m in messages:
        body = m.get("createSurface") or m.get("updateComponents") or {}
        for c in body.get("components", []):
            comps[c["id"]] = c
    found, levels, assertive = [], [], 0
    for cid, c in comps.items():
        kind, a = c["component"], _a11y(c)
        if kind == "Button" and not _has_text(cid, comps):
            found.append(f"Button '{cid}' has no name: give it a Text child "
                         "or @accessibility.label.")
        if kind in INPUTS and not (c.get("label") or a.get("label")):
            found.append(f"{kind} '{cid}' has no label.")
        if kind in ("Image", "AudioPlayer") and not (
                c.get("description") or a.get("label") or a.get("hidden")):
            found.append(f"{kind} '{cid}' is neither described nor hidden: "
                         "add a description, or @accessibility.hidden if "
                         "it is decorative.")
        if kind == "Video" and not a.get("label"):
            found.append(f"Video '{cid}' has no @accessibility.label.")
        if kind == "Text" and isinstance(c.get("text"), str):
            h = HEADING.match(c["text"])
            if h:
                levels.append((len(h.group(1)), cid))
        if a.get("live") == "assertive":
            assertive += 1
    previous = 0
    for level, cid in levels:
        if previous and level > previous + 1:
            found.append(f"Heading '{cid}' jumps from level {previous} "
                         f"to {level}.")
        previous = level
    if assertive > 1:
        found.append(f"{assertive} assertive live regions: they interrupt "
                     "the user; use 'polite' for all but urgent alerts.")
    return found


if __name__ == "__main__":
    # Lint the two return forms that a11y_surfaces.py writes to perf/.
    import json
    import pathlib
    for name in ("before", "after"):
        path = pathlib.Path(__file__).parent / "perf" / f"a11y_{name}.json"
        found = lint(json.loads(path.read_text())["first"]["messages"])
        print(f"{name}:" + ("" if found else " no problems found"))
        for line in found:
            print("  " + line)
