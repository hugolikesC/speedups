"""Count tile writes in a growing two-layer map preview.

At frame x both layers have x+1 rows and the same initial strip of
complete columns. Their right edges move in units of 1/span of a column.
Only complete columns are drawn. Since the row counts match, comparing
the numbers of new columns tests whether the layers have equal tile counts.

A matching pair takes one composite write per foreground tile. If sizes
differ, the renderer first crops or pads the backing into a buffer of
foreground size, adding one write per foreground tile.
"""

from random import Random


SOURCE = (
    "sum(2 * (x + 1) * (initial + ((front * x + lead) // span)) "
    "if (front * x + lead) // span != (back * x + lag) // span "
    "else (x + 1) * (initial + ((front * x + lead) // span)) "
    "for x in range(n))"
)


def generate(seed, n, h):
    rng = Random(seed)
    # Short previews show the opening of a 240-frame pan. Longer ones
    # use the full clip as the pan. Each frame reveals about half a
    # column. The backing starts about half a column behind but gains
    # one column per span of frame advances. The counts repeatedly
    # agree and differ as the edges pass integer column boundaries.
    span = max(240, n)
    spread = span // 14
    front = rng.randint(span // 2 - spread, span // 2 + spread)
    jitter = span // 20
    lag = span // 4 + rng.randint(-jitter, jitter)
    return SOURCE, {
        "n": n,
        "span": span,
        "initial": rng.randint(2, 9),
        "front": front,
        "back": front + 1,
        "lead": lag + span // 2,
        "lag": lag,
    }


def direct(params):
    n = params["n"]
    span = params["span"]
    initial = params["initial"]
    front, back = params["front"], params["back"]
    lead, lag = params["lead"], params["lag"]
    total = 0
    for x in range(n):
        visible = (front * x + lead) // span
        backing = (back * x + lag) // span
        tiles = (x + 1) * (initial + visible)
        total += 2 * tiles if visible != backing else tiles
    return total
