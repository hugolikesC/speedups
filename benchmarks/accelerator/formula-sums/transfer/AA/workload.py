"""Score close racing between two simulated agents on a straight track.

At 50 ticks per second the game's pace line advances 20 sectors per
second, or two fifths of a sector per tick. The scoreboard shows only
completed sectors. When the agents show the same count, the replay tool
scores the first agent's displayed distance against the pace line.
It adds the squared error in fifths of a sector over those ticks.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    # One agent uses 48 binary fractional bits per sector. The other
    # replays its speed rounded to 15 decimal places. An odd binary
    # increment ensures that decimal rounding always changes the rate.
    unit = 1 << 48
    scale = 10**15
    stride = rng.randrange(3*unit//8, 7*unit//16) | 1
    replay = (stride*scale + unit//2)//unit

    # Place both agents in sector zero, with the faster one a quarter
    # sector ahead. Rounding changes the gap by at most half a sector
    # over 10**15 ticks. The two counters keep tying and separating.
    mark = rng.randrange(12)
    if replay*unit > stride*scale:
        start, offset = mark*unit//16, (mark+4)*scale//16
    else:
        start, offset = (mark+4)*unit//16, mark*scale//16
    source = ("sum((5 * ((stride * x + start) // unit) - 2 * x)**2 "
              "for x in range(n) if ((stride * x + start) // unit) "
              "== ((replay * x + offset) // scale))")
    return source, {"n": n, "stride": stride, "start": start, "unit": unit,
                    "replay": replay, "offset": offset, "scale": scale}


def direct(params):
    n = params["n"]
    stride, start, unit = params["stride"], params["start"], params["unit"]
    replay, offset, scale = params["replay"], params["offset"], params["scale"]
    total = 0
    for x in range(n):
        shown = (stride*x + start)//unit
        if shown == (replay*x + offset)//scale:
            error = 5*shown - 2*x
            total += error*error
    return total
