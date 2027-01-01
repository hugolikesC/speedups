"""Museum opening hours in minutes after midnight."""

import json


def cases():
    def compact(value):
        return json.dumps(value, separators=(",", ":")).encode("ascii")

    sessions = [
        "sum",
        "sum(slot[1]-slot[0] for slot in hours)",
        {
            "gallery": 'Hall "B", east wing [level 2]',
            "hours": [[540, 720], [780, 1020], [1080, 1200]],
            "notice": "Last entry at 19:30, please arrive early!",
        },
    ]
    hours = compact(sessions)
    entries = (
        b'["ranges", "sum(1 for minute in range(opening,closing,interval))",'
        + compact({"opening": 540, "closing": 720, "interval": 30}) + b"]"
    )
    # Move both endpoints fifteen minutes later on each of three days.
    shifts = [[540, 1020], [[[1, 0, 15], [0, 1, 15]]], 3]
    delayed = b'["step","", ' + compact(shifts) + b"]"
    # Count whole half-hour visits as opening time grows by five minutes daily.
    visits = [7, 5, 455, 30, [0, 0, 1, 0, 0, 0, 0, 0, 0, 0]]
    blocks = b'["rounded", "", ' + compact(visits) + b"]"

    spaced = json.dumps(sessions, separators=(",   ", " : ")).encode("ascii")
    escaped = hours.replace(b'"sum"', b'"\\u0073um"', 1)
    return (
        ("Split gallery hours", hours),
        ("Morning admission slots", entries),
        ("Delayed opening and closing", delayed),
        ("Full visits across a week", blocks),
        ("Extra spaces in gallery hours", spaced),
        ("Escaped first letter of sum", escaped),
        ("Unexpected fourth field", blocks[:-1] + b",[]]"),
        ("Missing comma after step", delayed.replace(b'"step",', b'"step" ', 1)),
    )
