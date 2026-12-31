"""Synthetic distribution catalogue for map tiles from crewed survey aircraft."""

from random import Random


def _tiles(rng, n, width):
    for tile in range(n):
        strip, offset = divmod(tile, width)
        # Consecutive strips fly in opposite directions. Each sheet spans
        # eight columns of tiles and four strips on the ground.
        x = width - 1 - offset if strip % 2 else offset
        sheet = (strip // 4) * (width // 8) + x // 8
        change = rng.choice((-2, -1, -1, 0, 1, 1, 1, 1, 2))
        yield change, sheet, strip, tile


def _orders(rng, n, destinations):
    remaining = n
    job = 0
    while remaining:
        length = min(remaining, rng.randrange(6, 25))
        start = rng.randrange(n - length + 1)
        destination = rng.randrange(destinations)
        copies = rng.choice((1, 1, 1, 2))
        for tile in range(start, start + length):
            yield copies, destination, tile, job
        remaining -= length
        job += 1


def generate(seed, n):
    """Return six immutable tables, their join edges and the map sheet column."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected an integer from 1 through 8192")
    rng = Random(seed)
    width = rng.choice((16, 24, 32, 40))
    strips = (n + width - 1) // width
    destinations = max(1, n // 48)
    # A camera profile is identified by its native centimetres per pixel.
    cameras = (5, 8, 10, 15, 20, 25, 30)
    profile_count = min(len(cameras), max(1, strips // 3))
    profiles = tuple(rng.sample(cameras, profile_count))

    tiles = tuple(_tiles(rng, n, width))
    orders = tuple(_orders(rng, n, destinations))
    flights = tuple(
        (rng.choice((1, 1, 1, 1, 1, 0)), strip, rng.randrange(1, 13), rng.choice(profiles))
        for strip in range(strips)
    )
    levels = tuple(
        (1, native << level, level, native)
        for native in profiles
        for level in range(min(n, rng.randrange(2, 5)))
    )
    formats = tuple(
        (1, native, codec, quality)
        for native in profiles
        for codec, quality in ((1, 100), (2, 85), (3, 90))[:min(n, rng.randrange(1, 4))]
    )
    mirrors = tuple(
        (rng.choice((1, 1, 1, 1, 0)), rng.randrange(12), replica, destination)
        for destination in range(destinations)
        for replica in range(min(n, rng.randrange(1, 4)))
    )
    tables = tiles, orders, flights, levels, formats, mirrors
    edges = (
        (0, 3, 2),  # tile to delivery line
        (0, 2, 1),  # tile to flight strip
        (2, 3, 3),  # camera profile to resolution
        (2, 3, 1),  # camera profile to encoding
        (1, 1, 3),  # delivery destination to replica
    )
    return tables, edges, 1
