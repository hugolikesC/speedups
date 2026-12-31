"""Texture reads across a game view with foveated sampling and a spotlight."""

from random import Random


def _disk(comparison, center, offset, radius, inside, outside):
    constant = center * center + offset * offset - radius * radius
    return "if", comparison, 1, -2 * center, constant, inside, outside


def generate(seed, n):
    rng = Random(seed)
    span = max(0, n - 1)
    focus = span * rng.randint(43, 57) // 100
    light = span * rng.randint(61, 78) // 100
    maps = rng.randint(2, 4)
    taps = rng.choice((4, 9, 16))

    # Each pixel center determines the sampling rate for the entire pixel.
    outer = _disk("<=", focus, span // 20, max(2, span // 3), 2, 1)
    samples = _disk("<=", focus, span // 20, max(1, span // 8), 4, outer)
    shadow = _disk("<", light, span // 13, max(1, span // 6), taps, 0)
    return n, ("*", samples, ("+", maps, shadow))


def direct(n, expr):
    _, inner, cost = expr
    outer = inner[6]
    _, maps, shadow = cost
    focus = -inner[3] // 2
    light = -shadow[3] // 2
    # Vertical displacement is constant along the row.
    inner_limit = focus * focus - inner[4]
    outer_limit = focus * focus - outer[4]
    light_limit = light * light - shadow[4]
    high, medium, low = inner[5], outer[5], outer[6]
    lit, unlit = maps + shadow[5], maps + shadow[6]
    total = 0
    for x in range(n):
        dx = x - focus
        distance = dx * dx
        if distance <= inner_limit:
            samples = high
        elif distance <= outer_limit:
            samples = medium
        else:
            samples = low
        lx = x - light
        total += samples * (lit if lx * lx < light_limit else unlit)
    return total
