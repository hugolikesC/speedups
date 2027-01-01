"""Estimate weft yarn for narrow woven trim, in units of one warp pitch.

Each row has a ground pass across the full width. A contrasting diagonal
stripe moves left across the trim. Its centre snaps down to a whole thread
offset from the middle warp thread. Only the visible span gets an inlay,
with two short tails on each pass to secure the ends.

A raised band doubles the inlay near the centre crossing. Some designs add
a third pass within a narrower band. The estimate ignores yarn crimp.
"""

from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    edge = rng.randint(18, 30)
    radius = rng.randint(2, 6)
    tail = rng.randint(2, 5)
    d = rng.randint(5, 13)
    shift = rng.randint((d + 2) // 3, d - 1)
    # Start beyond the right edge and cross the middle thread at an exact row.
    start = edge + radius + rng.randint(1, 5)
    centre = (start * d + shift - 1) // shift
    b = shift * centre

    # The stripe covers all its threads if |y| <= edge - radius.
    # From there the overlap tapers by one thread for each step outward.
    reach = edge + radius
    partial = ("if", "y", "<", 0, 1, 0,
               ("+", reach + 1, "y"), ("-", reach + 1, "y"))
    span = ("if", "y", "<=", 1, 0, -(edge - radius)**2, 2 * radius + 1, partial)
    inlay = ("if", "y", "<=", 1, 0, -reach**2, ("+", 2 * tail, span), 0)

    def band(rows, inside, outside):
        return ("if", "x", "<=", 1, -2 * centre, centre**2 - rows**2, inside, outside)

    outer = rng.randint(7, 14)
    raised = band(rng.randint(1, outer - 2), 3, 2) if rng.randrange(2) else 2
    passes = band(outer, raised, 1)
    yarn = ("+", 2 * edge + 1, ("*", passes, inlay))
    return n, -shift, b, d, yarn


def direct(n, a, b, d, expr):
    """Intersect the stripe and trim as two inclusive thread intervals."""
    _, width, (_, passes, inlay) = expr
    _, tails, span = inlay[6]
    edge, radius = width // 2, span[6] // 2
    centre = -passes[4] // 2
    outer = isqrt(centre**2 - passes[5])
    detail = passes[6]
    inner = isqrt(centre**2 - detail[5]) if isinstance(detail, tuple) else -1

    yarn = 0
    for row in range(n):
        yarn += width
        offset = (a * row + b) // d
        left = max(-edge, offset - radius)
        right = min(edge, offset + radius)
        if left <= right:
            distance = abs(row - centre)
            layers = 1 + (distance <= outer) + (distance <= inner)
            yarn += layers * (right - left + 1 + tails)
    return yarn
