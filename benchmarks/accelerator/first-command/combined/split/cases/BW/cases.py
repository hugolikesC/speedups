"""Lamp shop orders and promotional prices in cents."""

import json


def _compact(value):
    return json.dumps(value, separators=(",", ":")).encode("ascii")


def _line(job, first=b",", second=b","):
    command, expression, data = map(_compact, job)
    return b"[" + command + first + expression + second + data + b"]"


def cases():
    order = (
        "sum",
        "sum(price * units for price, units in order)",
        {
            "order": [[2499, 3], [3150, 2], [1895, 4]],
            "lamps": ['Desk, 12" shade', 'Reading lamp "Arc" [brass]', "Wall lamp (small)"],
        },
    )
    sale = (
        "ranges",
        "sum(2499 - 20 * i for i in range(weeks))",
        {"weeks": 6, "lamp": "Desk"},
    )
    # The seasonal offer cuts the desk lamp price after six weeks.
    seasonal = ("curve", "", [12, ["if", "<", 0, 1, -6, 2499, 2299]])
    # For orders of one through twelve lamps, each complete pair saves 150 cents.
    pairs = ("rounded", "", [12, 1, 1, 2, [2499, 2499, -150, 0, 0, 0, 0, 0, 0, 0]])

    spaced = json.dumps(order, separators=(",  ", " : ")).encode("ascii")
    weekly = _line(sale, first=b", ")
    offer = _line(seasonal, second=b", ")
    bulk = _line(pairs, first=b", ", second=b", ")
    return (
        ("Order subtotal", _line(order)),
        ("Weekly markdowns", weekly),
        ("Seasonal price cut", offer),
        ("Pair discounts", bulk),
        ("Spaced order", b"[  " + spaced[1:-1] + b"  ]"),
        ("Escaped ranges", weekly.replace(b'"ranges"', br'"r\u0061nges"', 1)),
        ("Extra price list", offer[:-1] + b",[2499,2299]]"),
        ("Missing outer bracket", bulk[:-1]),
    )
