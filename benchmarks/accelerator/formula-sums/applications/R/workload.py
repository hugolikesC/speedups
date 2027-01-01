"""Score disagreements about scheduled frame boundaries.

A virtual display refreshes 120 times a second. Each source frame is
scheduled for two, three or four refreshes. The main and preview clocks
advance in integer subframe units per refresh. A new frame becomes active
as soon as a clock reaches a whole frame, including an exact boundary.

At refresh x the main clock selects frame f. Its nominal first refresh
is hold*f. If the preview selects another frame, charge one point for
the disagreement plus the squared distance in refresh ticks from that
nominal boundary. This also counts mismatches exactly on a boundary.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    hold = rng.choice((2, 3, 4))
    scale = 12_000_000
    nominal = scale//hold

    # The preview starts further into frame zero but advances a little
    # more slowly. In the first thousand refreshes the two clocks agree
    # at each nominal frame start. By the last refresh in that frame
    # only the preview has advanced. The main clock eventually catches up.
    rate = nominal + rng.choice((7, 11, 13, 17, 23, 29))
    trial = nominal - rng.choice((11, 17, 19, 23, 29, 31))
    start = rng.randint(60, 180) * (scale//1000)
    phase = rng.randint(570, 760) * (scale//1000)
    params = {"n": n, "hold": hold, "scale": scale, "rate": rate,
              "trial": trial, "start": start, "phase": phase}
    source = (
        "sum(1 + (x - hold * ((rate * x + start) // scale))**2 "
        "for x in range(n) if (rate * x + start) // scale != "
        "(trial * x + phase) // scale)"
    )
    return source, params


def direct(params):
    n, hold, scale = params["n"], params["hold"], params["scale"]
    rate, start = params["rate"], params["start"]
    trial, phase = params["trial"], params["phase"]
    score = 0
    for x in range(n):
        frame = (rate*x + start)//scale
        if frame != (trial*x + phase)//scale:
            distance = x - hold*frame
            score += 1 + distance*distance
    return score
