"""Normalization weight for a triangular shading tile.

A renderer blends the texels inside one triangle to make a single colour
sample. It tests texel centres and includes centres on an edge. The two
axis fades rise one unit per texel from a zero just outside the top and
left sides. A third, oblique brightness ramp adds a prescribed gain per
column and per row. Multiplying these three factors gives the weight

    (x + 1) * (y + 1) * (base + across*x + down*y).

The sum is the divisor for each accumulated colour channel. Common scale
factors for the ramps cancel in that division. An empty tile returns zero.
"""

from random import Random


def generate(seed, width, height):
    rng = Random(seed)
    # A single texel spans two drawing units on its axis, leaving an
    # integer position in the interior of that side for a vertex.
    w = max(2, width)
    h = max(2, height)
    p = rng.randint(max(1, h // 8), 5 * h // 8)
    q = rng.randint(max(1, w // 8), 5 * w // 8)

    # Vertices (0,0), (w,p), (q,h). The three inward half-planes
    # follow from the signed area against each directed edge.
    edges = ((p, -w, 0), (-h, q, 0), (h - p, w - q, w * h - p * q))
    # Convert centre coordinates to integer array indices. Round the
    # right side down because the left side is always an integer.
    dx = w - width + 1
    dy = h - height + 1
    rules = tuple((u, v, (2 * limit - u * dx - v * dy) // 2)
                  for u, v, limit in edges)

    base = rng.randint(16, 128)
    across = rng.randint(1, 8)
    down = rng.randint(1, 8)
    c = (base, base + across, base + down, across, base + across + down,
         down, 0, across, down, 0)
    return width, height, rules, c


def direct(width, height, rules, c):
    """Scan columns, computing the three inclusive edge limits once each."""
    if not width or not height:
        return 0
    (p, neg_w, top), (neg_h, q, left), (u, v, bottom) = rules
    w, h = -neg_w, -neg_h
    base, across, down = c[0], c[7], c[8]
    total = 0
    for x in range(width):
        first = (p * x - top + w - 1) // w
        last = min((left + h * x) // q, (bottom - u * x) // v)
        if last < first:
            continue
        start = (x + 1) * (base + across * x)
        slope = (x + 1) * down
        for y in range(height):
            if y > last:
                break
            if y >= first:
                total += (y + 1) * (start + slope * y)
    return total
