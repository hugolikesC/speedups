"""Texture reads for an animation editor's blur preview sweep.

At radius x pixels a square sprite gains an x-pixel transparent border
on all sides. A fresh blur runs one horizontal and one vertical pass,
each reading 2*x+1 samples per output pixel. Reusing a saved blur takes
one read per pixel, with transparent sampling beyond the saved border.

The editor accepts a relative kernel diameter error. Square the ratio
of the diameter difference to the diameter sum and multiply by the
artwork's strictness weight. A score of one or less permits reuse.
For diameters 2*x+1 and 2*cached+1, cancelling two in the ratio gives
(x-cached)/(x+cached+1). The integer comparison includes exact ties.
"""

from random import Random


def generate(seed, n, h):
    """Select one stored radius from the middle of the preview palette."""
    rng = Random(seed)
    core = 4*rng.randint(4, 24)
    # Only the first 256 radii have palette slots. The export sweep
    # can extend past the palette. An empty sweep uses radius zero.
    last = min(255, max(0, n-1))
    cached = (last*rng.randint(40, 55)+50)//100
    strictness = rng.randint(16, 36)
    source = (
        "sum((core + 2*x)**2 if (strictness*(x - cached)**2 <= (x + cached + 1)**2) "
        "else ((core + 2*x)**2 * (2*(2*x + 1))) for x in range(n))"
    )
    return source, dict(n=n, core=core, cached=cached, strictness=strictness)


def direct(params):
    """Count reads for each preview radius in the sweep."""
    n = params["n"]
    core = params["core"]
    cached = params["cached"]
    strictness = params["strictness"]
    offset = cached+1
    total = 0
    for x in range(n):
        twice = 2*x
        side = core+twice
        area = side*side
        delta = x-cached
        scale = x+offset
        if strictness*delta*delta <= scale*scale:
            total += area
        else:
            total += area*2*(twice+1)
    return total
