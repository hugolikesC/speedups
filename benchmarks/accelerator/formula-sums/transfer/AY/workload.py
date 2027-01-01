"""Pixels drawn while monitoring two automatic slide players.

A rehearsal monitor polls both slide counters and redraws a history plot
with one pixel column per poll so far. A status strip is always visible.
On disagreement it also shows a strip for each slide reached by the main
player, starting with slide zero. Every strip is lane pixels high. For
main slide m this gives m+2 strips on disagreement and one on agreement.
The total counts all redraws, including pixels drawn on previous polls.
"""

from random import Random


def generate(seed, n, h):
    """Generate two independent timer settings for n polls."""
    rng = Random(seed)
    # Both timers count from zero through their preset tick, inclusive.
    # The two clocks differ by a few ticks per tenth of a second. Poll
    # intervals have an exact tick count and slide holds use one extra tick.
    ticks = 100_000_000
    auxticks = ticks + rng.randint(1, 4)
    interval = rng.randint(9, 11)   # tenths of a second between polls
    duration = rng.randint(25, 30)  # tenths on the slide timer dial
    hold = duration*ticks + 1
    auxhold = duration*auxticks + 1

    # At poll zero both show the first slide. The auxiliary player is
    # 45 to 49 percentage points further through it. The rate gap is
    # interval*(auxticks-ticks)/(hold*auxhold) slides per poll. It adds
    # less than 0.01 slide over 10**15 polls. Each poll advances either
    # timer by less than 0.44 slide, keeping the changes staggered.
    start = rng.randint(26, 33)
    auxstart = start + rng.randint(45, 49)
    params = {
        "n": n,
        "step": interval*ticks,
        "phase": start*hold//100,
        "hold": hold,
        "auxstep": interval*auxticks,
        "auxphase": auxstart*auxhold//100,
        "auxhold": auxhold,
        "lane": rng.randint(3, 12),
    }
    source = (
        "sum((((x + 1) * lane) * ((((step * x) + phase) // hold) + 2)) "
        "if ((((step * x) + phase) // hold) != (((auxstep * x) + auxphase) // auxhold)) "
        "else ((x + 1) * lane) for x in range(n))"
    )
    return source, params


def direct(params):
    n, lane = params["n"], params["lane"]
    step, phase, hold = params["step"], params["phase"], params["hold"]
    auxstep = params["auxstep"]
    auxphase, auxhold = params["auxphase"], params["auxhold"]
    total = 0
    for x in range(n):
        main = (step*x + phase)//hold
        other = (auxstep*x + auxphase)//auxhold
        strip = (x + 1)*lane
        if main != other:
            total += strip*(main + 2)
        else:
            total += strip
    return total
