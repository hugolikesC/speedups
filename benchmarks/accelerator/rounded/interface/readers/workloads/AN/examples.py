"""Plan a diagonal indigo stripe on a two-colour woven sample.

Each weft row starts in indigo and finishes in undyed yarn. The planned
boundary advances in ticks, with one warp spacing divided into pitch ticks.
The loom normally rounds inward to whole crossings. Even the longest sample
uses at most 140 indigo crossings per row, leaving some undyed cloth.
"""

from random import Random


def examples(seed):
    """Return six supported calculations and two related extensions."""
    draw = Random(seed).randint
    n = draw(8, 256)
    pitch = draw(8, 15)
    line = dict(n=n, advance=draw(1, 4), phase=draw(0, pitch-1), pitch=pitch)
    stripe = dict(line, edge=draw(5, 12))
    cloth = dict(stripe, width=draw(160, 224))
    return (
        (
            "Indigo crossings",
            "sum(edge + (advance*x + phase)//pitch for x in range(n))",
            stripe,
        ),
        (
            "Undyed crossings",
            "sum(width - edge - (phase + x*advance)//pitch for x in range(n))",
            cloth,
        ),
        (
            "Weft length in tenths of a millimetre",
            "sum(dark * (edge + (advance*x + phase)//pitch) + "
            "plain * (width - edge - (phase + x*advance)//pitch) for x in range(n))",
            dict(cloth, dark=draw(7, 9), plain=draw(4, 6)),
        ),
        # In half-spacings the first k warp centres are 1, 3, ..., 2k-1.
        # Their signed offsets to the left of centre sum to k*(width-k).
        (
            "Indigo offset from the centreline",
            "sum((edge + (2*advance*x + 2*phase)//(2*pitch)) * "
            "(width - edge - (advance*x + phase)//pitch) for x in range(n))",
            cloth.copy(),
        ),
        # Negating a floor on the reflected line rounds the boundary outward.
        (
            "Outward rounding error in squared ticks",
            "sum(( -pitch*((-advance*x - phase)//pitch) - (phase + advance*x) )**2 "
            "for x in range(n))",
            line,
        ),
        # On the return pass the rows are sampled in reverse order.
        # The distance to the horizontal midline is in half-row units.
        (
            "Indigo spread about the horizontal midline on a reverse pass",
            "sum ( (last - 2*x) ** 2 * (edge + (phase + advance*(last-x)) // pitch) "
            "for x in range(n) )",
            dict(stripe, last=n-1),
        ),
        # Comparing the two rounding directions needs two distinct lines.
        (
            "Rows where inward and outward choices differ",
            "sum(-((-advance*x - phase)//pitch) - (advance*x + phase)//pitch "
            "for x in range(n))",
            line.copy(),
        ),
        # Squaring the squared error weights the largest misses more heavily.
        (
            "Fourth moment of outward rounding error",
            "sum(((pitch*((-advance*x - phase)//pitch) + (phase + advance*x))**2)**2 "
            "for x in range(n))",
            line.copy(),
        ),
    )
