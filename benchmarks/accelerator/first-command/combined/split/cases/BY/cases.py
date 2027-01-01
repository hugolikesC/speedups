"""Requests from a print shop making a three-panel folded leaflet."""

import json


def _compact(job, first, second):
    command, expression, data = (
        json.dumps(field, separators=(",", ":")).encode("ascii") for field in job
    )
    return b"[" + command + first + expression + second + data + b"]"


def cases():
    # The flap tucks inside the two wider panels. Six cartons fill the run.
    paper = (
        "sum",
        "copies*height_mm*(cover_mm+back_mm+flap_mm)",
        {"copies": 1500, "height_mm": 210, "cover_mm": 100,
         "back_mm": 100, "flap_mm": 97},
    )
    creases = (
        "ranges",
        "sum(2 for carton in range(boxes) for sheet in range(per_box))",
        {"boxes": 6, "per_box": 250},
    )
    route = (
        "walk", "",
        {"stations": [["Feed", "Fold flap"], ["Fold cover", "Pack"]],
         "ticket": 'Guide [100,100,97] mm, mark "inside" on flap.',
         "notes": ["Tray A/B", "Check fold, then stack."]},
    )
    # For shipment sizes 1 through 1500, ceil((x+1)/250) cartons are needed.
    cartons = ("rounded", "", [1500, 1, 250, 250, [0, 0, 1, 0, 0, 0, 0, 0, 0, 0]])

    area = _compact(paper, b",", b",")
    folds = _compact(creases, b", ", b",")
    path = _compact(route, b",", b", ")
    boxes = _compact(cartons, b", ", b", ")
    spaced = json.dumps(paper, separators=(",\t", " : ")).encode("ascii")
    return (
        ("Sheet area in square mm", area),
        ("Creases across cartons", folds),
        ("Folding station route", path),
        ("Cartons by shipment size", boxes),
        ("Spaced area request", b"[\t" + spaced[1:]),
        ("Escaped route command", path.replace(b'"walk"', br'"w\u0061lk"', 1)),
        ("Extra carton field", boxes[:-1] + b",[250]]"),
        ("Missing crease separator", folds.replace(b'", ', b'" ', 1)),
    )
