"""Mixed requests from a bakery preparing one day's cake orders."""

import json


def _compact(job):
    return json.dumps(job, separators=(",", ":")).encode("ascii")


def cases():
    # Each order names the cake, quantity, price in cents and icing message.
    sales = ["sum", "sum(order[1]*order[2] for order in orders)", {
        "orders": [
            ['Chocolate, 8" round', 2, 3850, 'Write "Bravo, team!"'],
            ["Lemon [mini]", 6, 950, "Ready, set, bake!"],
        ],
        "pickup": "Counter B (10:30-11:00)",
    }]
    icing = ["ranges", "sum(base+tier*extra for tier in range(tiers))",
             {"base": 12, "extra": 4, "tiers": 3}]
    # Pickup slots from index six onward incur the higher service fee.
    fees = ["curve", "", [9, ["if", ">=", 0, 1, -6, 350, 100]]]
    # Route x has 3 + 2*x cake boxes. A cart holds six boxes.
    carts = ["rounded", "", [12, 2, 8, 6, [6, 4, 5, 0, 0, 0, 0, 0, 0, 0]]]

    spaced = json.dumps(sales, separators=(",  ", " : ")).replace("[", "[  ", 1)
    return (
        ("Cake order subtotal", _compact(sales)),
        ("Tier icing minutes", _compact(icing).replace(b'","', b'", "', 1)),
        ("Late pickup fees", _compact(fees).replace(b'",[', b'", [', 1)),
        ("Cart loading minutes", _compact(carts).replace(b'",', b'", ', 2)),
        ("Spaced subtotal", spaced.encode("ascii")),
        ("Escaped icing command", _compact(icing).replace(b"ranges", br"ran\u0067es", 1)),
        ("Extra pickup field", _compact(fees + [["counter B"]])),
        ("Missing cart comma", _compact(carts).replace(b'"",', b'""', 1)),
    )
