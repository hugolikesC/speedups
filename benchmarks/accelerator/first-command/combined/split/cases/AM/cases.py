"""A lakeside bicycle hire shop with three docks and one service yard."""

import json


def _compact(command, expression, data, first=b",", second=b","):
    fields = (command, expression, data)
    cmd, text, payload = (
        json.dumps(field, separators=(",", ":")).encode("ascii") for field in fields
    )
    return b"[" + cmd + first + text + second + payload + b"]"


def cases():
    """Provide four dispatch requests, two equivalent spellings and two errors."""
    # Match hours hired to the hourly rate in cents for each bicycle model.
    fees = (
        "sum",
        "sum(h[1] * r[1] for h in hires for r in rates if h[0] == r[0])",
        {
            "hires": [['20" folding', 2], ["City, 3-speed", 4], ["Tandem [2]", 1]],
            "rates": [["City, 3-speed", 450], ["Tandem [2]", 900], ['20" folding', 600]],
        },
    )
    # Add one bike each day. Inspect the frame and both wheels on every bike.
    checks = _compact(
        "ranges",
        "sum(frame + 2 * wheel for day in range(n) for bike in range(first + day))",
        {"n": 5, "first": 8, "frame": 3, "wheel": 1},
        first=b", ",
    )
    # The service van joins the dock circuit from the yard at index three.
    route = _compact(
        "walk", "", [[1, 2, 0, 1], [6, 9, 5, 4], [[3, 1], [0, 3], [3, 7]]],
        second=b", ",
    )
    # Quote returns from zero to sixty minutes late at 90 cents per started quarter.
    late = _compact(
        "rounded", "", [61, 1, 14, 15, [0, 0, 90, 0, 0, 0, 0, 0, 0, 0]],
        first=b", ", second=b", ",
    )
    spaced = json.dumps(fees, separators=(",  ", " : ")).encode("ascii")
    return (
        ("Hourly hire revenue", _compact(*fees)),
        ("Fleet inspection minutes", checks),
        ("Service van circuit", route),
        ("Late return quotes", late),
        ("Spaced rate sheet", b"[  " + spaced[1:-1] + b"  ]"),
        ("Escaped van command", route.replace(b'"walk"', br'"w\u0061lk"', 1)),
        ("Extra quote field", late[:-1] + b",{}]"),
        ("Missing inspection comma", checks.replace(b'",{', b'"{', 1)),
    )
