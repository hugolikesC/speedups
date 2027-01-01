"""A choir block with four rows of eight, ten, twelve and fourteen singers."""

import json


def _compact(value):
    return json.dumps(value, separators=(",", ":")).encode("ascii")


def cases():
    block = {"rows": [8, 10, 12, 14], "section": 'Choir, block "East"'}
    count = _compact("sum(seats for seats in rows)")
    seats = b'["sum",' + count + b',' + _compact(block) + b']'
    layout = b'["ranges", "sum(8 + 2*r for r in range(0, 4))",' + _compact([]) + b']'

    route = {
        "stops": ["Side door", 'Aisle "B", left', "Rows [1-4]"],
        "seat_numbers": [[1, 8], [9, 18], [19, 30], [31, 44]],
    }
    aisle = b'["walk","", ' + _compact(route) + b']'

    # One pack of six seat labels per started group of six in each row.
    packs = _compact([4, 2, 8 + 5, 6, [0, 0, 1, 0, 0, 0, 0, 0, 0, 0]])
    labels = b'["rounded", "", ' + packs + b']'

    spaced = json.dumps(block, separators=(", ", " : ")).encode("ascii")
    return (
        ("Count seats", seats),
        ("Check row growth", layout),
        ("Find the choir aisle", aisle),
        ("Seat label packs", labels),
        ("Spaced seat count", b'[  "sum" ,  ' + count + b' ,  ' + spaced + b'  ]'),
        ("Escaped walk command", aisle.replace(b'"walk"', br'"w\u0061lk"', 1)),
        ("Extra row list", aisle[:-1] + b',[1,2,3,4]]'),
        ("Missing label comma", b'["rounded", "" ' + packs + b']'),
    )
