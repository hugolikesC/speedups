import random

TITLE = "Stage equipment case labels in delivery order"
DESCRIPTION = (
    "The venue crew prints a sheet of up to 24 case labels in order of setup "
    "time, then by stop number on the delivery route from the loading dock. "
    "Cases for the same stop and time keep their scan order."
)


def make(n, seed):
    rng = random.Random(seed)
    stops = (
        ("Stage left", ("Cable reels", "Microphone stands", "Direct boxes")),
        ("Drum riser", ("Cymbal stands", "Kick pedals", "Drum clamps")),
        ("Keyboard riser", ("Keyboard stands", "Sustain pedals", "Power supplies")),
        ("Stage right", ("Guitar stands", "Pedalboards", "Patch cables")),
        ("Monitor desk", ("Headphones", "Cue mixers", "Belt packs")),
    )
    rows = []
    remaining = 0
    for scan in range(1, n + 1):
        # Each cart carries cases for one stop and one setup slot.
        if remaining == 0:
            minute = 8 * 60 + 15 * rng.randrange(20)
            stop = rng.randint(1, len(stops))
            location, contents = stops[stop - 1]
            remaining = rng.randint(1, 4)
        rows.append((minute, stop, location, rng.choice(contents), f"FC-{scan:04d}"))
        remaining -= 1
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return row[1]


def limit(n):
    return min(n, 24)
