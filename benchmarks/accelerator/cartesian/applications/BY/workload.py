"""A gift retailer's catalogue of mix-and-match offers."""

from random import Random


def _mug(rng):
    grams = rng.randint(250, 720)
    cost = rng.randint(180, 1000) + grams // 2
    target = cost * rng.randint(145, 215) // 100
    price = (target // 100) * 100 + 99
    discounts = (0, 0, 5, 10) if price < 1500 else (5, 10, 10, 15, 20)
    return price, cost, grams, rng.choice(discounts)


def _pack(rng, sizes, mass_range, cost_per_gram):
    units = rng.choice(sizes)
    grams = rng.randint(*mass_range)
    cost = cost_per_gram * grams + rng.randint(4, 25)
    target = cost * rng.randint(140, 195) // 100
    price = 5 * ((target + 4) // 5)
    return units, price, cost, grams


def _delivery(rng):
    zone = rng.randint(1, 8)
    carton = rng.choice((70, 90, 110, 140))
    fixed = 120 + 32 * zone + carton // 2 + rng.randint(0, 90)
    rate = 70 + 42 * zone + rng.randint(0, 50)
    postage = 0 if rng.randrange(5) == 0 else 399 + 200 * ((zone - 1) // 3)
    return postage, fixed, rate, carton


def _columns(i):
    return tuple(("col", i, k) for k in range(4))


def _margin():
    price, cost, mug_g, discount = _columns(0)
    teas, tea_price, tea_cost, tea_g = _columns(1)
    biscuits, biscuit_price, biscuit_cost, biscuit_g = _columns(2)
    postage, fixed, rate, carton_g = _columns(3)

    extras = ("+", ("*", teas, tea_price), ("*", biscuits, biscuit_price))
    supplies = ("+", ("*", teas, tea_cost), ("*", biscuits, biscuit_cost))
    contents_g = ("+", ("*", teas, tea_g), ("*", biscuits, biscuit_g))
    gross_g = ("+", ("+", carton_g, mug_g), contents_g)
    base = ("+", ("-", price, cost), ("-", postage, fixed))

    # One cent is 1,000 units. A percentage point of one cent is 10 units.
    net_base = ("*", 1000, ("-", base, supplies))
    net_sales = ("*", ("*", 10, ("-", 100, discount)), extras)
    freight = ("*", rate, gross_g)
    return ("-", ("+", net_base, net_sales), freight)


def generate(seed, n):
    """Return four independent offer lists and an exact contribution formula."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("n must be an integer from 1 through 8192")
    rng = Random(seed)
    mugs = tuple(_mug(rng) for _ in range(n))
    tea = tuple(
        _pack(rng, (4, 6, 8, 10, 12, 15, 20), (3, 8), 3)
        for _ in range(max(1, n // 2))
    )
    biscuits = tuple(
        _pack(rng, (2, 4, 6, 8, 10, 12), (14, 40), 2)
        for _ in range(max(1, n // 3))
    )
    delivery = tuple(_delivery(rng) for _ in range(max(1, n // 16)))
    return (mugs, tea, biscuits, delivery), _margin()
