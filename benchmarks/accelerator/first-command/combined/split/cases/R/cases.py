"""Pear crates weighed, stacked and moved through a packing shed."""

import json


def cases():
    def compact(job, separator=","):
        fields = (json.dumps(field, separators=(",", ":")) for field in job)
        return ("[" + separator.join(fields) + "]").encode("ascii")

    weighing = (
        "sum",
        "sum(gross - tare for gross in weights)",
        {"lot": 'Bosc, grade "A" [east]', "tare": 420, "weights": [8820, 9010, 8640]},
    )
    stacking = (
        "ranges",
        "sum(first + x * growth for x in range(n))",
        {"first": 8, "growth": 2, "n": 5},
    )
    route = [
        ["Weighing", "Rack [3], upper"],
        ["Rack [3], upper", 'Dock "B"'],
        ['Dock "B"', "Weighing"],
    ]
    walk = compact(("walk", "", route))
    stacks = compact(stacking, ", ")
    # Five orders start at eight crates and grow by two. A cart holds six.
    count_loads = [0, 0, 1, 0, 0, 0, 0, 0, 0, 0]
    trips = compact(("rounded", "", [5, 2, 13, 6, count_loads]), ", ")
    spaced = json.dumps(weighing, separators=(",  ", " : ")).encode("ascii")
    return (
        ("Net pear weight", compact(weighing)),
        ("Crates across five stacks", stacks),
        ("Cart route through the shed", walk),
        ("Cart trips for five orders", trips),
        ("Spaced weight record", spaced),
        ("Escaped stacking command", stacks.replace(b"ranges", br"\u0072anges", 1)),
        ("Extra route field", walk[:-1] + b',["Weighing"]]'),
        ("Missing comma before route", walk.replace(b'"",', b'""', 1)),
    )
