"""Builds catalog/catalog.json: the A2UI basic catalog plus our own entries.

    python scripts/build_catalog.py

The app has one catalog, under its own id, so that our components can sit
inside basic ones (a RecipeCard inside a List) and our function can be used
anywhere a basic one can. The basic part comes from the Agent SDK, so it
always matches the SDK version in requirements.txt.
"""
import json
import pathlib

from a2ui.core.basic_catalog import BasicCatalog

ROOT = pathlib.Path(__file__).resolve().parent.parent
CATALOG_ID = "https://dinner-planner.example/catalogs/v1/catalog.json"


def build() -> dict:
    ours = json.loads((ROOT / "catalog" / "dinner_components.json").read_text(encoding="utf-8"))
    doc = BasicCatalog("1.0").to_json()
    doc["$id"] = doc["catalogId"] = CATALOG_ID
    doc["title"], doc["description"] = ours["title"], ours["description"]
    doc["instructions"] = (doc.get("instructions") or "") + "\n\n" + ours["instructions"]
    doc["components"].update(ours["components"])
    doc["functions"].update(ours["functions"])
    doc["$defs"]["anyComponent"]["oneOf"] = [
        {"$ref": f"#/components/{name}"} for name in doc["components"]]
    doc["$defs"]["anyFunction"]["oneOf"] = [
        {"$ref": f"#/functions/{name}"} for name in doc["functions"]]
    return doc


if __name__ == "__main__":
    out = ROOT / "catalog" / "catalog.json"
    doc = build()
    out.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {out.relative_to(ROOT)}: {len(doc['components'])} components, "
          f"{len(doc['functions'])} functions")
