"""Estimate the work of realigning token offsets after a text edit.

Two windows list candidate token boundaries around a predicted match.
Moving both offsets together is more plausible than moving them apart.
The aligner uses six pairs of parallel limits around the window centers,
including a drift estimate calibrated in fixed point. Their intersection
is an outer polygon for an ellipse in joint progress and relative drift.

At an accepted pair (x,y), the scorer compares every pair of spans
ending there, including empty spans for gaps and initialization. Each
pair has a fixed setup cost and two scans per side. The x+1 left spans
have lengths 0 through x, so two scans average x tokens. The right
side averages y. We total integer work units for this candidate stage.
"""

from math import isqrt
from random import Random


def generate(seed, width, height):
    rng = Random(seed)
    # Measure displacements in half tokens, with doubled coordinates
    # X=2*x-(width-1), Y=2*y-(height-1). The shorter window limits the
    # shared context. Retain a small search radius in very short texts.
    context = max(8, min(width, height))
    progress = rng.randint(125, 145) * context // 100
    drift = rng.randint(35, 45) * context // 100
    scale = 1 << 20
    gain = scale + rng.randrange(-16383, 16384, 2)
    # Odd gain is coprime to the fixed point denominator. The other
    # directions test P, P+/-2D and P+/-6D for P=X+Y and D=X-Y.
    directions = ((gain, -scale), (1, 1), (3, -1), (-1, 3), (7, -5), (-5, 7))
    rules = []
    for u, v in directions:
        # On (P/progress)^2+(D/drift)^2 <= 1 the greatest value of
        # 2*(u*X+v*Y) is the length of the scaled normal below. Rounding
        # down preserves both inclusive integer comparisons.
        radius = isqrt(((u + v) * progress)**2 + ((u - v) * drift)**2) // 2
        center = u * (width - 1) + v * (height - 1)
        rules.append((u, v, (radius + center) // 2))
        rules.append((-u, -v, (radius - center) // 2))

    # On an n by n window with n>=128, |P|<=4n/5 and |D|<=n/5 fit
    # inside the ellipse. Counting parity-compatible P/2 and D/2 gives
    # at least (2*floor(2n/5)+1)*floor(n/10) candidates. The last two
    # directions imply |D|<0.56n, leaving at most 0.56n+1 rows per x.
    setup = rng.randint(2, 9)
    left, right = rng.randint(1, 4), rng.randint(1, 4)
    # (x+1)*(y+1)*(setup+left*x+right*y)
    c = (setup, setup + left, setup + right, left, setup + left + right,
         right, 0, left, right, 0)
    return width, height, tuple(rules), c


def direct(width, height, rules, c):
    """Check the six projection windows and charge each accepted pair."""
    if not width or not height:
        return 0
    ((gain, neg_scale, drift_hi), (_, _, drift_back),
     (_, _, end), (_, _, before),
     (_, _, a_hi), (_, _, a_back), (_, _, b_hi), (_, _, b_back),
     (_, _, p_hi), (_, _, p_back), (_, _, q_hi), (_, _, q_back)) = rules
    scale = -neg_scale
    start = -before
    a_lo, b_lo, p_lo, q_lo = -a_back, -b_back, -p_back, -q_back
    setup, left, right = c[0], c[7], c[8]
    total = 0
    for x in range(width):
        # Drift and joint progress both bound y for this source offset.
        aligned = gain * x
        lo = max(start - x, -((drift_hi - aligned) // scale))
        hi = min(end - x, (aligned + drift_back) // scale)
        if hi < 0 or lo >= height or lo > hi:
            continue
        base = setup + left * x
        row = 0
        for y in range(height):
            if y < lo:
                continue
            if y > hi:
                break
            along = x + y
            twice = 2 * (x - y)
            if not (a_lo <= along + twice <= a_hi and b_lo <= along - twice <= b_hi):
                continue
            six = 3 * twice
            if p_lo <= along + six <= p_hi and q_lo <= along - six <= q_hi:
                row += (y + 1) * (base + right * y)
        total += (x + 1) * row
    return total
