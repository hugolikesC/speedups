"""Count coverage samples for a rising animation trail on a virtual canvas.

Each horizontal pixel column x has a bright tip and a glow reaching down
to row zero. Screen rows increase downwards. Two projections of the same
straight trail use slightly different vertical scales and origins. Divide
each signed position by 2**24 subpixels per row and round down, including
for negative heights. The main projection gives tip row y. Its inclusive
glow span contains 1-y pixels. The preview projection gives row z.

When the tips agree the renderer takes one coverage sample per pixel.
When they differ it supersamples the whole main span to smooth the edge
during a scale transition. The score counts all samples before clipping.

The preview starts 7/16 to 9/16 row higher and rises 30 to 62 subpixels
less per column. The continuous tips cross at a positive column and stay
within one row throughout the first 200,000 columns. For the first 1000
the gap lies strictly between 1/3 and 2/3 row. The main tip rises between
1/4 and 1/3 row per column, so every five columns contain a row change.
Just before that change the preview has already entered the next row.
Just after it the two projections agree.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    scale = 1 << 24
    # Both increments are odd, so each reduced period is exactly 2**24.
    rise = rng.randrange(scale//4 + 1, scale//3, 2)
    drift = rng.randrange(30, 64, 2)
    origin = rng.randrange(-4*scale, scale)
    gap = rng.randint(7*scale//16, 9*scale//16)
    samples = rng.choice((4, 8, 16))
    main = (-rise, origin, scale)
    preview = (drift-rise, origin-gap, scale)
    single = (1, 0, -1, 0, 0, 0, 0, 0, 0, 0)
    multiple = (samples, 0, -samples, 0, 0, 0, 0, 0, 0, 0)
    return n, main, "==", preview, single, multiple


def direct(n, left, rel, right, yes, no):
    """Advance the two tips by one column and count samples on the span."""
    dy, main, units = left
    dz, preview, preview_units = right
    assert rel == "=="
    single, multiple = yes[0], no[0]
    count = 0
    for _ in range(n):
        y = main // units
        z = preview // preview_units
        count += (1-y) * (single if y == z else multiple)
        main += dy
        preview += dz
    return count
