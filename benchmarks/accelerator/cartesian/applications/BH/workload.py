"""Arithmetic work for two ways to apply dense spectral calibration matrices."""

from random import Random


def _run(rng, tile):
    # Sessions hold complete batches, typically within a target frame budget.
    frames = rng.choice((48, 64, 96, 128, 192, 256, 384, 512)) - rng.randrange(8)
    budget = rng.choice((128, 256, 512, 1024, 2048))
    batches = max(1, budget // frames)
    return frames, (-frames) % tile, batches, tile


def _axis(rng, tile, widths):
    nominal = rng.choice(widths)
    omitted = rng.randrange(nominal // 8 + 1)
    active = nominal - omitted
    return active, (-active) % tile, nominal, omitted


def _padded(table):
    return "+", ("col", table, 0), ("col", table, 1)


def _cost(rows, inner, columns):
    # Each dot uses inner multiplications and one fewer addition.
    return "*", ("*", rows, columns), ("-", ("*", 2, inner), 1)


def generate(seed, n):
    """Return independent run, input, intermediate and output catalogues."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected a catalogue length from 1 to 8192")
    rng = Random(seed)
    tile = rng.choice((8, 16, 32))
    runs = tuple(_run(rng, tile) for _ in range(n))
    options = (
        (128, 256, 512, 1024, 2048),
        (24, 32, 48, 64, 96, 128, 192, 256, 384, 512, 768),
        (8, 16, 32, 64, 96, 128, 192, 256, 512),
    )
    axes = tuple(tuple(_axis(rng, tile, widths) for _ in range(n)) for widths in options)

    m, k, h, p = (_padded(i) for i in range(4))
    all_rows = ("*", ("col", 0, 2), m)
    separate = ("+", _cost(all_rows, k, h), _cost(all_rows, h, p))
    combined = ("+", _cost(k, h, p), _cost(all_rows, k, p))
    return (runs, *axes), ("-", separate, combined)
