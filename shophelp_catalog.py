"""ShopHelp's own catalog on the agent side (Chapter 20)."""

import json
from pathlib import Path

from a2ui.core import Catalog
from a2ui.core.basic_catalog import BasicCatalog
from a2ui.inference_formats import ExpressFormatFactory
from a2ui.processor import A2uiGenerator, CatalogConfig

BASIC_ID = "https://a2ui.org/specification/v1_0/catalogs/basic/catalog.json"
SHOPHELP_ID = "https://shophelp.example/catalogs/v1/catalog.json"

SHOPHELP_CATALOG = Catalog.from_json(
    json.loads((Path(__file__).parent / "shophelp_catalog.json").read_text(encoding="utf-8")))

GENERATOR = A2uiGenerator(
    catalogs=[CatalogConfig(catalog=BasicCatalog("1.0")),
              CatalogConfig(catalog=SHOPHELP_CATALOG)],
    inference_format_factory=ExpressFormatFactory(),
)


def make_catalog_processor(capabilities=None):
    """A processor for the catalogs this renderer said it supports.

    capabilities is the a2uiRendererCapabilities a client sent. With none,
    assume a client that knows both catalogs.
    """
    if capabilities is None:
        capabilities = {"1.0": {"supportedCatalogIds": [BASIC_ID, SHOPHELP_ID]}}
    return GENERATOR.create_processor(capabilities)
