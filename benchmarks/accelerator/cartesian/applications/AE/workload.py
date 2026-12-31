"""Ink needed for alternative print runs of food labels, in picolitres."""

from random import Random


def _formula():
    width, height, side, end = (("col", 0, i) for i in range(4))
    band, colour, black, reserve = (("col", 1, i) for i in range(4))
    cartons, packs, spares, samples = (("col", 2, i) for i in range(4))
    colour_rate, black_rate, startup, purge = (("col", 3, i) for i in range(4))

    span = ("-", width, ("*", 2, side))
    body = ("-", ("-", height, ("*", 2, end)), ("+", band, reserve))
    # A nanolitre per square millimetre times coverage in thousandths
    # gives picolitres per square millimetre for that zone.
    header_ink = ("*", band, ("*", colour, colour_rate))
    body_ink = ("*", body, ("*", black, black_rate))
    per_label = ("*", span, ("+", header_ink, body_ink))
    labels = ("+", ("+", ("*", cartons, packs), spares), ("+", samples, startup))
    return ("+", ("*", labels, per_label), ("*", purge, 1_000_000))


def generate(seed, n):
    """Sample formats, artwork, orders and press settings independently."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("n must be an integer from 1 to 8192")
    rng = Random(seed)
    formats, artwork, orders, settings = [], [], [], []

    for _ in range(n):
        width = rng.randint(56, 140)
        height = rng.randint(48, 72) + (width - 56) // 3
        side = rng.randint(1, 3) + width // 60
        end = rng.randint(1, 3) + height // 70
        formats.append((width, height, side, end))

    for _ in range(max(1, n // 2)):
        # A colour header above black information text and a blank lot strip.
        artwork.append((rng.randint(7, 16), rng.randint(350, 900),
                        rng.randint(80, 260), rng.randint(3, 7)))

    for _ in range(n):
        packs = rng.choice((6, 8, 12, 12, 24))
        cartons = rng.randint(16, 640)
        # Round the spare-label allowance up once per order.
        spares = (packs * cartons * rng.randint(3, 17) + 999) // 1000
        samples = 2 + cartons // 80
        orders.append((cartons, packs, spares, samples))

    for _ in range(max(1, n // 8)):
        colour_rate = rng.randint(3, 8)
        black_rate = rng.randint(1, 4)
        startup = rng.randint(8, 60)
        purge = 20 * colour_rate + 15 * black_rate + rng.randint(20, 100)
        settings.append((colour_rate, black_rate, startup, purge))

    return (tuple(formats), tuple(artwork), tuple(orders), tuple(settings)), _formula()
