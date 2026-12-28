"""Five public synthetic calibration streams. Only the developer split uses these generators."""
from bisect import bisect_right
from random import Random

NAMES = ("parcel", "lighting", "playback", "allocation", "lookup")


def cases(seed):
    rng = Random(seed)

    # An ordered stack of parcel weights, then several lighter parcels.
    limits = tuple(500 * i for i in range(1, 26))
    prices = tuple(375 + 104*i + rng.randrange(81) for i in range(len(limits) + 1))
    parcel = tuple(sorted(rng.sample(range(1, 12501), 192))) + tuple(rng.sample(range(1, 1501), 20))

    # Total power of scheduled circuits while inspecting a few times of day.
    starts = [rng.randrange(0, 78000, 120) for _ in range(108)]
    lights = tuple((s, s + rng.randrange(6, 68)*120, rng.randrange(3, 101)*10) for s in starts)
    anchors = rng.sample(range(0, 84000, 120), 8)
    lighting = tuple(rng.choice(anchors) + rng.randrange(120) for _ in range(240))

    # One cheap display rule, a handful of exact settings occurring often.
    maximum = rng.choice((720, 1080, 1440))
    playback = tuple(rng.choice((0, 360, 480, 540, 720, 1080, 1440, 2160)) for _ in range(256))

    # A warehouse switches from repeated carton heights to arbitrary heights,
    # then a custom order around a second standard. A zero height is unspecified.
    bins = tuple((rng.randrange(50, 620), rng.randrange(5, 110)) for _ in range(42))
    allocation = (tuple(rng.choice((0, 80, 200, 300)) for _ in range(64))
                  + tuple(rng.sample(range(1, 630), 112))
                  + tuple(rng.randrange(450, 485) for _ in range(64)))

    # Find the section containing a scattered, almost always distinct byte offset.
    sections = tuple(sorted(rng.sample(range(1, 500_000), 2047)))
    lookup = tuple(rng.sample(range(500_000), 160))
    return {
        "parcel": (("parcel", (limits, prices)), parcel),
        "lighting": (("lighting", lights), lighting),
        "playback": (("playback", maximum), playback),
        "allocation": (("allocation", bins), allocation),
        "lookup": (("lookup", sections), lookup),
    }


def prepare(data):
    name, rows = data
    if name == "parcel":
        limits, prices = rows

        def solve(x):
            for i, limit in enumerate(limits):
                if x < limit:
                    return prices[i]
            return prices[-1]

    elif name == "lighting":
        def solve(x):
            watts = 0
            for start, end, power in rows:
                if start <= x < end:
                    watts += power
            return watts

    elif name == "playback":
        def solve(x):
            if x == 0:
                return None
            return 360 <= x <= rows

    elif name == "allocation":
        def solve(x):
            if x == 0:
                return ()
            clearance = 5 if x <= 200 else 10
            return tuple(i for i, (height, slots) in enumerate(rows)
                         if slots >= 50 and x <= height - clearance)

    elif name == "lookup":
        def solve(x):
            return bisect_right(rows, x)

    else:
        raise ValueError("unknown development case")
    return solve


def reference(data, x):
    name, rows = data
    if name == "parcel":
        limits, prices = rows
        return prices[bisect_right(limits, x)]
    if name == "lighting":
        return sum(w for s, t, w in rows if s <= x) - sum(w for s, t, w in rows if t <= x)
    if name == "playback":
        return None if x == 0 else not (x < 360 or rows < x)
    if name == "allocation":
        if x == 0:
            return ()
        required = x + (5 if x <= 200 else 10)
        return tuple(i for i, (h, n) in enumerate(rows) if h >= required and n >= 50)
    if name == "lookup":
        return sum(limit <= x for limit in rows)
    raise ValueError("unknown development case")
