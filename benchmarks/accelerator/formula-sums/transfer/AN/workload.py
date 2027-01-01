"""Count decorative vignette layouts for a printed invitation.

A vignette hangs from a horizontal rule on a square design grid. Its
anchor is x steps right and y steps down from the upper left. The fold,
two angled text panels and a ribbon limit where the anchor may go.
Guide positions already allow for the size of the central motif.

A star and a crescent occupy distinct sites on the top rule from column
zero through x. The star has x+1 choices and the crescent has x left.
The thread down to the anchor can be plain or carry one bead in any
available ink at one of the y sites above the anchor. These choices
give the same set of star and crescent placements for every thread.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    across = max(n - 1, 0)
    down = max(h - 1, 0)
    # The guide coordinates use the same projections as the anchor.
    # The side panel starts at the first excluded coordinate.
    fold = (across + down) * rng.randint(7, 11) // 100
    side = 1 + (2*across + down) * rng.randint(31, 33) // 100
    foot = (across + 2*down) * rng.randint(31, 33) // 100
    ribbon = across * rng.randint(25, 30) // 100
    inks = rng.randint(2, 8)
    source = ("sum(((x + 1) * x) * (1 + (inks * y)) for x in range(n) for y in range(h) "
              "if (x + y) >= fold and ((2 * x) + y) < side "
              "and (x + (2 * y)) <= foot and (x - y) <= ribbon)")
    params = dict(n=n, h=h, fold=fold, side=side, foot=foot, ribbon=ribbon, inks=inks)
    return source, params


def direct(params):
    n, h = params["n"], params["h"]
    fold, side = params["fold"], params["side"]
    foot, ribbon, inks = params["foot"], params["ribbon"], params["inks"]
    if not n or not h:
        return 0
    total = 0
    rows = range(h)
    for x in range(n):
        marks = (x + 1) * x
        for y in rows:
            diagonal = x + y
            if (diagonal >= fold and diagonal + x < side
                    and diagonal + y <= foot and x - y <= ribbon):
                total += marks * (1 + inks * y)
    return total
