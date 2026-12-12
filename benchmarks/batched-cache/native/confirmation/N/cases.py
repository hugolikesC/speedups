"""Synthetic ruler redraws and print clipping in a drawing application."""

from random import Random
from struct import pack

WIDTH, HEIGHT = 29700, 21000  # Landscape A4 in hundredths of a millimetre.


def metric(tick):
    """Signed sixteenths of an inch to hundredths of a mm. Ties go away from zero."""
    if len(tick) > 8:
        return None
    try:
        value = int(tick)
    except ValueError:
        return None
    magnitude = (abs(value) * 635 + 2) // 4
    return -magnitude if value < 0 else magnitude


def rulers(rng):
    # The two rulers share a signed origin. Zoom around the centre of the view.
    x, y = -4 * rng.randint(2, 7), 4 * rng.randint(-3, 3)
    for step, direction in ((4, 1), (2, -1), (1, 1)):
        for frame in range(10):
            top = [f"{x + i * step:+d}" for i in range(-10, 11)]
            left = [f"{y + i * step:+d}" for i in range(-6, 7)]
            yield top + left
            if frame < 9:
                x += direction * step * rng.randint(1, 2)
                y += step * rng.randint(-1, 1)


def clip(segment):
    """Return two big-endian unsigned coordinate pairs, or None for no stroke."""
    if len(segment) > 48:
        return None
    try:
        x, y, u, v = map(int, segment.split(","))
    except ValueError:
        return None
    if not (0 <= x <= WIDTH and 0 <= u <= WIDTH and 0 <= y <= HEIGHT and 0 <= v <= HEIGHT):
        dx, dy = u - x, v - y
        # Intersect the parameter interval [a/b, c/d] with each axis's bounds.
        a, b, c, d = 0, 1, 1, 1
        for start, change, limit in ((x, dx, WIDTH), (y, dy, HEIGHT)):
            if change == 0:
                if not 0 <= start <= limit:
                    return None
                continue
            if change > 0:
                entry, exit_at = -start, limit - start
            else:
                entry, exit_at = start - limit, start
            den = abs(change)
            if entry * b > a * den:
                a, b = entry, den
            if exit_at * d < c * den:
                c, d = exit_at, den
            if a * d >= c * b:
                return None
        # The clipped coordinates are nonnegative. Round once, with ties up.
        u, v = x + (dx * c + d // 2) // d, y + (dy * c + d // 2) // d
        x, y = x + (dx * a + b // 2) // b, y + (dy * a + b // 2) // b
    if x == u and y == v:
        return None
    return pack(">4H", x, y, u, v)


def hatches(rng):
    # One batch per rectangular patch. Draw neighbouring strokes in reverse
    # directions to reduce travel with the pen up.
    directions = ((1, 0), (0, 1), (1, 1), (1, -1), (2, 1), (1, 2), (2, -1), (-1, 2))
    for row in range(4):
        for col in range(6):
            cx = col * (WIDTH // 5) + rng.randint(-650, 650)
            cy = row * (HEIGHT // 3) + rng.randint(-650, 650)
            p, q = rng.choice(directions)
            scale = max(abs(p), abs(q))
            radius = rng.randint(1750, 2800) // scale
            pitch = rng.randint(85, 130) // scale
            half = rng.randint(12, 24)
            batch = []
            for i in range(-half, half + 1):
                x, y = cx - i * pitch * q, cy + i * pitch * p
                span = -radius if (i + half) % 2 else radius
                dx, dy = span * p, span * q
                batch.append(f"{x-dx},{y-dy},{x+dx},{y+dy}")
            yield batch


def cases(seed):
    yield "n-ruler-redraw", metric, list(rulers(Random(seed)))
    yield "n-hatch-export", clip, list(hatches(Random(seed + 1)))
