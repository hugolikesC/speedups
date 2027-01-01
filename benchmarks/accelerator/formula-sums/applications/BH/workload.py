"""Count mosaic tiles drawn for two projections on the same rhythm.

Two screens show an expanding mosaic. Each video refresh adds a row,
and each animation cue adds a strip of columns. The tint changes every
refresh, so the renderer draws the whole mosaic anew. It can share one
render between screens on the same cue. Otherwise the front screen is
one cue ahead, so the two widths sum to twice the front width less one
strip. Each distinct mosaic costs its width times its height in tiles.
"""

from random import Random


SOURCE = (
    "sum((rows + x) * (2 * (cols + strip * ((frontstep * x + frontphase) // frontspan)) - strip) "
    "if (frontstep * x + frontphase) // frontspan > (rearstep * x + rearphase) // rearspan "
    "else (rows + x) * (cols + strip * ((frontstep * x + frontphase) // frontspan)) "
    "for x in range(n))"
)


def generate(seed, n, h):
    """Choose local clock readings for about 60 refreshes and 24 cues per second."""
    rng = Random(seed)
    # Units are quarter nanoseconds. Each floor counts complete cue
    # periods after applying the local phase at the first refresh.
    k = rng.randint(33_317_000, 33_349_000)
    frontstep, frontspan = 2*k + 1, 5*k + 2
    rearstep, rearspan = frontstep + 2, frontspan + 5

    # The rate difference is exactly 1/(frontspan*rearspan) cues per
    # refresh. At most 10**15 refreshes add less than 0.037 cues of
    # drift. With the chosen lead, the unrounded front position stays
    # between 0.35 and 0.48 cues ahead. Hence the integer cue indices
    # match or differ by one. The rear step is just over 2/5 of a cue,
    # so each five-refresh window samples both outcomes.
    phase = rng.randint(5, 40)
    lead = rng.randint(36, 44)
    return SOURCE, {
        "n": n,
        "rows": rng.randint(4, 18),
        "cols": rng.randint(8, 32),
        "strip": rng.randint(1, 4),
        "frontstep": frontstep,
        "frontphase": (phase+lead)*frontspan//100,
        "frontspan": frontspan,
        "rearstep": rearstep,
        "rearphase": phase*rearspan//100,
        "rearspan": rearspan,
    }


def direct(params):
    """Accumulate tile draws one refresh at a time."""
    n = params["n"]
    rows, cols, strip = params["rows"], params["cols"], params["strip"]
    frontstep = params["frontstep"]
    frontphase = params["frontphase"]
    frontspan = params["frontspan"]
    rearstep = params["rearstep"]
    rearphase = params["rearphase"]
    rearspan = params["rearspan"]
    total = 0
    for x in range(n):
        front = (frontstep*x + frontphase)//frontspan
        rear = (rearstep*x + rearphase)//rearspan
        width = cols + strip*front
        if front > rear:
            total += (rows+x)*(2*width-strip)
        else:
            total += (rows+x)*width
    return total
