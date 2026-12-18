import json, copy, pathlib
from a2ui.core.basic_catalog import BasicCatalog
from a2ui.utils import validate_payload
B="https://a2ui.org/specification/v1_0/catalogs/basic/catalog.json"
def surf(fixed):
    A=lambda d: d if fixed else None
    comps=[
     {"id":"root","component":"Card","child":"body"},
     {"id":"body","component":"Column","children":["title","row","reason","tools","status"]},
     {"id":"title","component":"Text","text":"### Return an item"},
     {"id":"row","component":"Row","children":["pic","name"]},
     {"id":"pic","component":"Image","url":"https://img.shophelp.example/shoes.png","variant":"icon"},
     {"id":"name","component":"Text","text":"Trail running shoes, size 42"},
     {"id":"reason","component":"TextField","label":"Reason for return","value":{"@path":"/reason"}},
     {"id":"tools","component":"Row","children":["edit","remove"]},
     {"id":"edit","component":"Button","child":"edit_icon","action":{"event":{"name":"edit_item"}}},
     {"id":"edit_icon","component":"Icon","name":"edit"},
     {"id":"remove","component":"Button","child":"remove_icon","action":{"event":{"name":"remove_item"}}},
     {"id":"remove_icon","component":"Icon","name":"delete"},
     {"id":"status","component":"Text","text":{"@path":"/status"},"variant":"caption"}]
    if fixed:
        d={c["id"]:c for c in comps}
        d["pic"]["description"] = "Blue trail running shoes"
        d["edit"]["@accessibility"] = {"label": "Edit return"}
        d["remove"]["@accessibility"] = {"label": "Delete item from return"}
        d["edit_icon"]["@accessibility"] = {"hidden": True}
        d["remove_icon"]["@accessibility"] = {"hidden": True}
        d["status"]["@accessibility"] = {"live": "polite"}
    return [{"version":"1.0","createSurface":{"surfaceId":"return_"+("after" if fixed else "before"),"catalogId":B,"components":comps,
            "dataModel":{"reason":"","status":"Return window closes in 12 days"}}}]
# Writes perf/a11y_before.json and perf/a11y_after.json for perf/axe_check.mjs.
OUT = pathlib.Path(__file__).parent / "perf"
for f in (False,True):
    m=surf(f); validate_payload([BasicCatalog("1.0")],m)
    path = OUT / f"a11y_{'after' if f else 'before'}.json"
    path.write_text(json.dumps({"first":{"text":"Here is the return form.","messages":m},"second":{"text":"","messages":[]}}))
    print("wrote", path)
