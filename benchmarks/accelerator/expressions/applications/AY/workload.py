"""Feasible lab, sleeve and voucher options for batches of photo print packs."""

from random import Random


def _lab(rng):
    # Faster bulk lines charge more for setup but less for each print.
    finish = rng.choice((0, 0, 0, 1, 1, 2))
    line = rng.randrange(3)
    paper = rng.randint(3, 6) + 2 * finish
    processing = 7 - 2 * line + rng.randrange(2)
    setup = rng.randint(100, 300) + 450 * line
    return finish, paper, processing, setup


def _offer(rng, labs):
    finish = rng.choice(labs)[0]
    prints = rng.choice((12, 20, 24, 24, 36, 36, 48, 50, 60, 72, 100))
    unit = rng.randint(13, 17) + 2 * finish - (2 if prints >= 48 else 0)
    # Price each pack just below a half-dollar increment.
    price = ((prints * unit + 125) // 50) * 50 - 1
    packs = rng.choice((10, 15, 20, 30, 50, 80, 120))
    return finish, prints, price, packs


def _sleeve(rng):
    capacity = rng.choice((12, 20, 24, 36, 50, 60, 72, 100))
    material = 7 + capacity // 5 + rng.randrange(6)
    sealing = rng.randint(3, 9)
    insert = rng.choice((0, 0, 4, 8, 12))
    return capacity, material, sealing, insert


def _voucher(rng):
    minimum = rng.choice((199, 299, 399, 499, 599, 799, 999, 1299, 1499))
    discount = 25 * rng.randint(1, minimum // 100)
    credit = rng.choice((0, discount // 2, discount))
    fee = rng.randint(1, 6)
    return minimum, discount, credit, fee


def _margin():
    _, prints, price, packs = (("col", 0, i) for i in range(4))
    _, paper, processing, setup = (("col", 1, i) for i in range(4))
    _, sleeve, sealing, insert = (("col", 2, i) for i in range(4))
    _, discount, credit, fee = (("col", 3, i) for i in range(4))

    receipts = ("+", ("-", price, discount), credit)
    printing = ("*", prints, ("+", paper, processing))
    packing = ("+", sleeve, ("+", sealing, insert))
    cost = ("+", ("+", printing, packing), fee)
    return "-", ("*", packs, ("-", receipts, cost)), setup


def generate(seed, n):
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected an integer from 1 through 8192")
    rng = Random(seed)
    labs = tuple(_lab(rng) for _ in range((n + 3) // 4))
    offers = tuple(_offer(rng, labs) for _ in range(n))
    # The shop always stocks one large sleeve and offers the regular price.
    sleeves = ((100, 32, 6, 0),) + tuple(_sleeve(rng) for _ in range((n - 1) // 6))
    vouchers = ((0, 0, 0, 0),) + tuple(_voucher(rng) for _ in range((n - 1) // 8))
    edges = ((0, 0, "==", 0), (0, 1, "<=", 0), (0, 2, ">=", 0))
    return (offers, labs, sleeves, vouchers), edges, 1, _margin()
