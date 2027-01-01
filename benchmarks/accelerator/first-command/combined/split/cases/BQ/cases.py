"""Paint drying schedules for batches of sample panels."""

import json


def cases():
    def compact(value):
        return json.dumps(value, separators=(",", ":")).encode("ascii")

    # Each row gives the number of panels and the drying time in minutes.
    batches = {
        "batches": [[3, 45], [6, 45], [9, 30]],
        "labels": ['Rack A, "satin"', "Rack B [blue]", "Rack C: matte"],
        "note": 'Do not stack until the sign reads "dry", even on rack [B].',
    }
    order = ["sum", "sum(row[0]*row[1] for row in batches)", batches]
    panels = compact(order)

    # Larger batches need more time between coats.
    pauses = compact(["ranges", "sum(flash+extra*i for i in range(n))",
                      {"n": 6, "flash": 10, "extra": 2}]).replace(b'",', b'", ', 1)

    # A fan starts after three batches. Separately, quote 45 rack-minutes
    # per six panels or part thereof, starting with three panels.
    fan = b'["curve","", ' + compact([6, ["if", "<", 0, 1, -3, 45, 30]]) + b']'
    racks = b'["rounded", "", ' + compact([6, 3, 8, 6, [0, 0, 45, 0, 0, 0, 0, 0, 0, 0]]) + b']'

    spaced = json.dumps(order, separators=(",  ", " : ")).encode("ascii")
    escaped = pauses.replace(b'"ranges"', b'"\\u0072anges"', 1)
    return (
        ("Panel minutes", panels),
        ("Between coats", pauses),
        ("Fan start", fan),
        ("Whole racks", racks),
        ("Spaced panel order", spaced),
        ("Escaped command", escaped),
        ("Extra fan field", fan[:-1] + b',"dry"]'),
        ("Scalar rack data", compact(["rounded", "", 45])),
    )
