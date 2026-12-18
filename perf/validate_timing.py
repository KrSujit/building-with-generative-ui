import time
from a2ui.core.basic_catalog import BasicCatalog
from a2ui.utils import validate_payload
B = "https://a2ui.org/specification/v1_0/catalogs/basic/catalog.json"
cat = [BasicCatalog("1.0")]
for n in (10, 100, 1000):
    rows = [{"id": f"r{i}", "component": "Text", "text": {"@path": f"/items/{i}"}} for i in range(n)]
    msg = [{"version": "1.0", "createSurface": {"surfaceId": "s", "catalogId": B,
            "components": [{"id": "root", "component": "Column", "children": [r["id"] for r in rows]}] + rows}}]
    validate_payload(cat, msg)
    t = time.perf_counter()
    for _ in range(5): validate_payload(cat, msg)
    print(n, f"{(time.perf_counter() - t) / 5 * 1000:.1f} ms")
