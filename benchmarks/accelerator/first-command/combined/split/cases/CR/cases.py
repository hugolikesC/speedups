"""Courier distance requests for a depot and two parcel lockers."""

import json


def cases():
    def compact(data):
        return json.dumps(data, separators=(",", ":")).encode("ascii")

    # Metres and traversal counts for two laps of the delivery circuit.
    records = {
        "legs": [[350, 2], [420, 2], [700, 2]],
        "stops": ["Depot", 'Locker "A", west', "Locker B [return]"],
        "note": 'Read "next, stop" before returning to the depot.',
    }
    query = "sum(leg[0]*leg[1] for leg in legs)"
    laps = compact(["sum", query, records])

    # Compare distances between all pairs of proposed lockers on one road.
    pairs = (b'["ranges", "sum((i-j)*spacing for i in range(n) for j in range(i))",'
             + compact({"n": 6, "spacing": 350}) + b']')

    # Start at different stops or advance an odometer and a leg counter.
    visits = [[1, 2, 0], [350, 420, 700], [[0, 6], [1, 4], [2, 0]]]
    route = b'["walk","", ' + compact(visits) + b']'
    advances = [[[1, 0, metres], [0, 1, 1]] for metres in (350, 420, 700)]
    meter = b'["step", "", ' + compact([[0, 0], advances, 7]) + b']'

    spaced = json.dumps(["sum", query, records], separators=(",  ", " : "))
    escaped = pairs.replace(b"spacing", b"spac\\u0069ng")
    return (
        ("Recorded metres", laps),
        ("Locker pairs", pairs),
        ("Partial circuit", route),
        ("Courier odometer", meter),
        ("Spaced distances", spaced.encode("ascii")),
        ("Escaped spacing", escaped),
        ("Unsupported walks command", route.replace(b'"walk"', b'"walks"')),
        ("Missing expression", compact(["step", [[0, 0], advances, 7]])),
    )
