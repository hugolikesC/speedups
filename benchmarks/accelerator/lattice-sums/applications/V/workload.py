"""Score motion beyond the first pixel in pairs of synthetic photographs.

A bright point moves horizontally at a fixed speed. Each pair samples the
point twice, less than one pixel apart. Coordinates use 16 or 32 ticks per
pixel. The pixel index is the coordinate divided by that scale, rounded
down even to the left of the origin. The grid extends in both directions.

For each pair, integrate squared distance outside the first pixel along
the straight path between the exposures. Multiply by three to keep integer
units and weight by the point's relative brightness. A path extending s
ticks past the boundary contributes brightness times s cubed. Landing
exactly on an edge adds zero. The score is in brightness-weighted ticks³.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    scale = rng.choice((16, 32))
    direction = rng.choice((-1, 1))
    speed = rng.randrange(scale // 2 + 1, scale, 2)
    start = rng.randrange(-scale // 2, scale // 2)
    separation = rng.randint(scale // 4, scale // 2)
    brightness = rng.randint(1, 4)

    # Odd speed visits every phase once per scale pairs. The second
    # sample precedes the next pair because separation is below speed.
    step = direction * speed
    second = start + direction * separation
    left = (step, start, scale)
    right = (step, second, scale)

    # The exit edge is y+1 moving right and y moving left. When the
    # pixels differ, the distance beyond it is c + u*x + v*y ticks.
    c = second - scale if direction > 0 else -second
    u = speed
    v = -direction * scale
    cube = (c**3, 3*c*c*u, 3*c*c*v, 3*c*u*u, 6*c*u*v, 3*c*v*v,
            u**3, 3*u*u*v, 3*u*v*v, v**3)
    yes = tuple(brightness * coefficient for coefficient in cube)
    return n, left, "!=", right, yes, (0,) * 10


def direct(n, left, rel, right, yes, no):
    """Measure overshoot geometrically for each pair with distinct pixels."""
    step, start, scale = left
    advance, second, ticks = right
    brightness = abs(yes[9]) // (scale**3)
    edge_offset = 1 if step > 0 else 0
    spill = 0
    for pair in range(n):
        pixel = (start + step * pair) // scale
        position = second + advance * pair
        if pixel != position // ticks:
            edge = (pixel + edge_offset) * scale
            distance = abs(position - edge)
            spill += distance * distance * distance
    return brightness * spill
