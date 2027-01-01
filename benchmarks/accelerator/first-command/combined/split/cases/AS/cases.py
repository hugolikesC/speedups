"""Ceramic tiles cut to fit a tapering border, measured in millimetres."""

import json


def cases():
    def compact(value):
        return json.dumps(value, separators=(",", ":")).encode("ascii")

    widths = [300, 275, 250, 225, 200, 175, 150, 125]
    area_job = [
        "sum",
        "sum((width - step*x)*height for x in range(n))",
        {"width": 300, "step": 25, "height": 300, "n": 8},
    ]
    band_job = [
        "ranges",
        "sum(cut for cut in cuts if low <= cut < high)",
        {"cuts": widths, "low": 150, "high": 250},
    ]
    sequence = [
        ["fit", '12" wet saw blade'],
        ["set fence", widths],
        ["label", "Border A, left [glazed]"],
    ]
    # Each cut edge needs ceil(width / 100) pieces of ceramic trim.
    trim = [8, -25, 399, 100, [0, 0, 1, 0, 0, 0, 0, 0, 0, 0]]

    area = compact(area_job)
    band = compact(band_job).replace(b'","', b'", "', 1)
    steps = compact(["step", "", sequence]).replace(b'"",', b'"", ', 1)
    pieces = compact(["rounded", "", trim]).replace(b'",', b'", ', 2)
    spaced = json.dumps(area_job, separators=(",  ", " : ")).encode("ascii")
    escaped = pieces.replace(b"rounded", br"r\u006funded", 1)
    return (
        ("Area of fitted tiles", area),
        ("Widths in the middle band", band),
        ("Saw setup and cut sequence", steps),
        ("Trim pieces per border", pieces),
        ("Extra spaces in area request", spaced),
        ("Escaped trim command", escaped),
        ("Extra offcut record", area[:-1] + b',{"offcuts":[25,50]}]'),
        ("Missing comma after saw command", steps.replace(b'"step",', b'"step"', 1)),
    )
