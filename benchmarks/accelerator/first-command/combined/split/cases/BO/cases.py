"""Weekend market receipts, booth hire and porter routes."""

import json


def _compact(request):
    return json.dumps(request, separators=(",", ":")).encode("ascii")


def cases():
    # Each sale lists the number sold and unit price in cents.
    sales = ["sum", "sum(lot[0] * lot[1] for lot in sales)", {
        "sales": [[7, 450], [12, 225], [3, 800]],
        "stall": 'Saturday, "Jam & Pickles" [west]',
        "tags": ["fruit, local", "2 for $8!", "gate B (covered)"],
    }]
    hire = ["ranges",
            "sum(setup + hourly*(end-start+1) for end in range(n) for start in range(end+1))",
            {"n": 8, "setup": 600, "hourly": 425}]

    # Six covered pitches cost more. A porter circles three market aisles.
    booths = ["curve", "", [18, ["if", "<", 0, 1, -6, 1500, 900]]]
    route = ["walk", "", [[1, 2, 0], [3, 4, 2], [[0, 2], [2, 4], [1, 0]]]]

    quotes = _compact(hire)
    spaced = json.dumps(sales, separators=(",  ", " : ")).encode("ascii")
    escaped = quotes.replace(b'"ranges"', br'"\u0072anges"', 1)
    return (
        ("produce receipts", _compact(sales)),
        ("hourly booth quotes", quotes),
        ("covered pitches", _compact(booths).replace(b'",""', b'", ""', 1)),
        ("porter circuit", _compact(route).replace(b'"",', b'"", ', 1)),
        ("spaced receipts", spaced),
        ("escaped quote command", escaped),
        ("extra route field", _compact(route + [[2, 1]])),
        ("missing pitch expression", _compact([booths[0], booths[2]])),
    )
