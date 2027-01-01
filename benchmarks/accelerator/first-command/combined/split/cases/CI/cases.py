"""Requests from a sawmill planning trim cuts in millimetres."""

import json


def _compact(value):
    return json.dumps(value, separators=(",", ":")).encode("ascii")


def _line(job, first, second):
    command, expression, data = map(_compact, job)
    return b"[" + command + first + expression + second + data + b"]"


def cases():
    # Each cut ticket lists incoming length, finished length and board count.
    trim = ("sum", "sum((row[0]-row[1])*row[2] for row in cuts)", {
        "cuts": [[2480, 2400, 6], [1875, 1800, 4], [2120, 2100, 8]],
        "ticket": 'Cedar, rack [B] - mark "keep" on long ends.',
    })
    # A sample set uses progressively longer pieces from identical blanks.
    samples = ("ranges", "sum(blank-(first+pitch*x) for x in range(n))",
               {"blank": 2430, "first": 2100, "pitch": 25, "n": 11})
    # Rough ends need 48, 42, 36, 30 and then at least 24 mm removed.
    ends = ("curve", "", [9, ["if", "<=", 0, 1, -3, ["-", 48, ["*", 6, "x"]], 24]])
    # Each 300 mm block takes a 3 mm saw cut. Sum the remaining lengths.
    blocks = ("rounded", "", [8, 13, 2410, 303, [2410, 13, -303, 0, 0, 0, 0, 0, 0, 0]])

    spaced = json.dumps(trim, separators=(",  ", " : ")).encode("ascii")
    sizes = _line(samples, b", ", b",")
    remainders = _line(blocks, b", ", b", ")
    return (
        ("trim ticket", _line(trim, b",", b",")),
        ("sample lengths", sizes),
        ("rough ends", _line(ends, b",", b", ")),
        ("block offcuts", remainders),
        ("spaced ticket", b"[  " + spaced[1:-1] + b"  ]"),
        ("escaped command", sizes.replace(b'"ranges"', br'"\u0072anges"', 1)),
        ("extra field", _compact(trim + ({"rack": "B"},))),
        ("missing comma", remainders.replace(b'"", ', b'""', 1)),
    )
