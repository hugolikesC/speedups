"""Count preview pixels for candidate repeat spacings on two textile bands.

A pick is one row of weft. The two patterns repeat every x+1 and y+1 picks.
For each accepted pair the designer previews every combination of starting
phases, rendering one repeat of each band at one pixel row per pick.
"""

from random import Random


def generate(seed, width, height):
    rng = Random(seed)
    # Finished pick lengths in fixed-point units of a reference pick.
    # The second band shrinks slightly. Its odd length is coprime to p.
    p = 1 << 20
    q = p - rng.randrange(1, 4096, 2)
    xmax = max(0, width - 1)
    ymax = max(0, height - 1)

    # Target pitches are the midpoints of the two offered ranges.
    # Work in doubled lengths to keep half-pick targets exact. Scale the
    # tolerance with the span. The shortest swatch allows at least one
    # reference pick so that rounding both target pitches is feasible.
    unit = max(p // 2, (p * xmax + q * ymax) * rng.randint(10, 12) // 100)
    rules = []
    # Check swatches of one repeat each and three repeats against one.
    # Their combined length and the offset of their ends when lined up
    # must both stay close to the design. Four signs bound both deviations.
    for a, b, limit in ((p, q, 4 * unit), (3 * p, q, 9 * unit), (p, 3 * q, 9 * unit)):
        for u, v in ((a, b), (-a, -b), (a, -b), (-a, b)):
            rules.append((2 * u, 2 * v, limit + u * xmax + v * ymax))

    # On large square grids the middle third of each axis fits jointly.
    # Each deviation is capped at 3 units by the long swatches. In units
    # of tolerance the short boundary joins (1.5, 2.5) to (2.5, 1.5)
    # in the quadrant where both deviations are positive.

    # With band widths s and t pixels, C and R picks give C*R phase
    # pairs at s*C + t*R pixels each. Expand C=x+1 and R=y+1.
    s = rng.randint(3, 12)
    t = rng.randint(3, 12)
    c = (s + t, 2 * s + t, s + 2 * t, s, 2 * (s + t), t, 0, s, t, 0)
    return width, height, tuple(rules), c


def direct(width, height, rules, c):
    """Enumerate the spacing pairs for the three swatches in this job."""
    if not width or not height:
        return 0
    xmax, ymax = width - 1, height - 1
    p, q, bound = rules[0]
    p //= 2
    q //= 2
    short = bound - p * xmax - q * ymax
    long_first = rules[4][2] - 3 * p * xmax - q * ymax
    long_second = rules[8][2] - p * xmax - 3 * q * ymax
    s, t = c[7], c[8]
    total = 0
    for x in range(width):
        # max(abs(a+b), abs(a-b)) = abs(a) + abs(b). Each swatch
        # therefore caps the absolute deviation of the second pitch.
        dx = abs(2 * x - xmax) * p
        slack = min(short - dx, long_first - 3 * dx, (long_second - dx) // 3)
        if slack < 0:
            continue
        span = slack // q
        low = (ymax - span + 1) // 2
        high = (ymax + span) // 2
        if low > high:
            continue
        first_pixels = s * (x + 1)
        subtotal = 0
        for y in range(height):
            if y > high:
                break
            if y >= low:
                repeat = y + 1
                subtotal += repeat * (first_pixels + t * repeat)
        total += (x + 1) * subtotal
    return total
