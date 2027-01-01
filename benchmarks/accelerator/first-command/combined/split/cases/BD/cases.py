"""Synthetic passenger counts and sailing plans for a tidal ferry circuit."""

import json


def cases():
    def compact(value):
        return json.dumps(value, separators=(",", ":")).encode("ascii")

    # Each row carries a service name, departure count and riders per trip.
    riders = ["sum", "sum(row[1]*row[2] for row in sailings)", {
        "sailings": [['Ebb, "West Quay"', 3, 21], ["Flood [pier 2]", 2, 34]],
        "notes": ["Return via Inlet, East", "Gate A [blue], dock {2}"],
    }]
    # One rider per assigned sailing, all arriving at low tide.
    waits = ["ranges", "sum(delay + gap*i for i in range(n))",
             {"delay": 8, "gap": 15, "n": 5}]
    # Four landings with crossing minutes and two itinerary requests.
    trip = ["walk", "", [[1, 2, 3, 0], [16, 14, 18, 11], [[0, 4], [2, 7]]]]
    # Three sailings per hour in slots 2 through 5, one otherwise.
    tide = ["curve", "", [8, ["if", "<=", 1, -7, 10, 3, 1]]]

    spaced = json.dumps(riders, separators=(",  ", " : ")).encode("ascii")
    escaped = compact(trip).replace(b'"walk"', br'"\u0077alk"', 1)
    return (
        ("Passengers by tide", compact(riders)),
        ("Low tide waits", b"[" + b", ".join(map(compact, waits)) + b"]"),
        ("Landing circuit", compact(trip)),
        ("Peak tide departures", compact(tide)),
        ("Spaced passenger manifest", spaced),
        ("Escaped circuit command", escaped),
        ("Extra tide field", compact(tide + [["flood"]])),
        ("Missing circuit expression", compact([trip[0], trip[2]])),
    )
