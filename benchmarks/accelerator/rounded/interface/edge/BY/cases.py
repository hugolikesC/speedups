"""Scanner logs at marker edges and on the return trip."""


def cases():
    outward = {"n": 17, "start": 480, "advance": 120, "pitch": 600}
    triples = (
        "sum(24 + 12*((start+advance*x)//pitch)"
        " + 8*(((advance*x+start)//pitch)**3 - 3*((start+advance*x)//pitch)**2"
        " + 2*((advance*x+start)//pitch)) for x in range(n))"
    )
    # The cart reaches trailing edges on scans 1, 6, 11 and 16.
    counts = [0] + [1]*5 + [2]*5 + [3]*5 + [4]
    full = sum(24 + 12*m + 8*m*(m-1)*(m-2) for m in counts)

    returning = {"n": 13, "base": 6, "advance": 150, "lag": 150, "pitch": 600}
    pairs = (
        "sum(32 + (base + ((-advance*x-lag)//pitch))"
        " * (16 + 8*(base-1 + (-(lag+x*advance)//pitch))) for x in range(n))"
    )
    # The return trip starts a quarter pitch short of the sixth edge.
    counts = [5]*4 + [4]*4 + [3]*4 + [2]
    back = sum(32 + 16*m + 8*m*(m-1) for m in counts)

    replay = {"n": 13, "start": 500, "advance": 125, "pitch": 1000}
    history = (
        "sum(48 + 12*((start+2*advance*x)//pitch)"
        " + 8*(x+1)*(((start+x*advance+x*advance)//pitch)**2"
        " - ((2*x*advance+start)//pitch)) for x in range(n))"
    )
    # Two advances per scan. Replay each ordered pair for every scan to date.
    counts = [0]*2 + [1]*4 + [2]*4 + [3]*3
    logs = sum(48 + 12*m + 8*i*m*(m-1) for i, m in enumerate(counts, 1))

    drift = triples.replace("start+advance*x", "start+(advance+1)*x", 1)
    zero = pairs.replace("//pitch", "//(pitch-4*lag)")
    quartic = history.replace("(x+1)", "(x+1)**2")
    return (
        ("Ordered triples at marker edges", triples, outward, full),
        ("Signed return offsets", pairs, returning, back),
        ("Pair history after double advances", history, replay, logs),
        ("Different slopes with identical counts", drift, outward.copy(), None),
        ("Pitch reduced to zero", zero, returning.copy(), None),
        ("Quartic history cost", quartic, replay.copy(), None),
    )
