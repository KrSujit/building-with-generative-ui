"""ShopHelp's macros (Chapter 16).

The model calls OrderCard("A1042", ...) and StatusBadge($/order/status).
Python code expands each call into basic catalog components, filling in
details from the shop's records that the model never sees.
"""

from a2ui.builder.v1_0 import (AccessibilityAttributes, Action, Button, Card,
                               Column, Divider, DynamicString, Icon, Row, Text)
from a2ui.core.basic_catalog import BasicCatalog
from a2ui.processor import A2uiRequestProcessor
from a2ui.transformers.macros import MacroExpander, macro

# A stand-in for the shop's order database.
ORDERS = {
    "A1042": {"item": "Blue merino jumper", "status": "Shipped",
              "eta": "Thursday 18 December", "carrier": "Parcelway",
              "address": "14 Elm Road, Leeds LS6 2AB"},
}

STATUS_ICONS = {"Shipped": "check", "Out for delivery": "arrowForward",
                "Delivered": "home", "Delayed": "warning"}


@macro
def StatusBadge(status: DynamicString, icon: str = "check") -> Row:
    """A small status line with an icon, such as "Shipped".

    Args:
        status: The status text, usually bound to data, such as $/order/status.
        icon: A basic catalog icon name.
    """
    return Row(align="center", children=[
        Icon(name=icon, accessibility=AccessibilityAttributes(hidden=True)),
        Text(id="text", text=status,
             accessibility=AccessibilityAttributes(live="polite")),
    ])


@macro
def OrderCard(order_id: str, on_track: Action) -> Card:
    """Shows one order, looked up from the shop's records by its number.

    Args:
        order_id: The order number, such as A1042.
        on_track: The action for the Track parcel button.
    """
    order = ORDERS.get(order_id)
    if order is None:
        raise ValueError(f"There is no order {order_id}. "
                         "Ask the user to check the number.")
    return Card(child=Column(children=[
        Text(id="title", text=f"### Order {order_id}"),
        Text(id="item", text=order["item"]),
        Row(align="center", children=[
            Icon(name=STATUS_ICONS.get(order["status"], "info"),
                 accessibility=AccessibilityAttributes(hidden=True)),
            Text(id="status", text=f"{order['status']}, arrives {order['eta']}",
                 accessibility=AccessibilityAttributes(live="polite")),
        ]),
        Divider(),
        Text(id="address", variant="caption",
             text=f"{order['carrier']} to {order['address']}"),
        Button(id="track", child=Text(text="Track parcel"),
               action=on_track, variant="primary"),
    ]))


def make_macro_processor(macros=(OrderCard, StatusBadge), passthrough=None):
    """Returns (processor, expander) for the basic catalog plus our macros."""
    options = {} if passthrough is None else {"passthrough_components": passthrough}
    expander = MacroExpander(list(macros), on_error="raise", **options)
    catalogs = expander.transform_catalogs([BasicCatalog("1.0")])
    return A2uiRequestProcessor(catalogs), expander
