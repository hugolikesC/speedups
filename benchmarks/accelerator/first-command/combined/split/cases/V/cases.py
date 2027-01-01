"""Plan artwork and video previews for four spans of a model roller coaster."""

import json


def cases():
    def compact(value):
        return json.dumps(value, separators=(",", ":")).encode("ascii")

    # The map records each span's printed length in mm and its caption.
    spans = {"spans": [[32, 'Lift "A", west'], [44, "Crest [north]"],
                       [68, "Drop, then turn!"], [26, "Return -> station"]]}
    length = "sum(span[0] for span in spans)"
    frames = "sum((last-first+1)*frames for last in range(n) for first in range(last+1))"
    clips = {"n": 4, "frames": 12}

    # Follow the preview loop, then give the last two spans more screen time.
    loop = [[1, 2, 3, 0], [12, 12, 18, 18], [[0, 4], [3, 2]]]
    timing = [4, ["if", "<", 0, 1, -2, 12, 18]]
    plan = compact(["ranges", frames, clips])
    walk = compact(["walk", "", loop])
    spaced = json.dumps(["sum", length, spans], separators=(",   ", " : "))

    return (
        ("Map length", compact(["sum", length, spans])),
        ("All continuous clips", plan.replace(b'",', b'", ', 1)),
        ("Preview from two stops", walk),
        ("Slow final spans", b'["curve", "", ' + compact(timing) + b']'),
        ("Spaced map", spaced.replace("[", "[  ", 1).encode("ascii")),
        ("Escaped clip command", plan.replace(b'"ranges"', b'"\\u0072anges"', 1)),
        ("Unexpected fourth field", walk[:-1] + b',[2,3]]'),
        ("Missing first comma", plan.replace(b'"ranges",', b'"ranges"', 1)),
    )
