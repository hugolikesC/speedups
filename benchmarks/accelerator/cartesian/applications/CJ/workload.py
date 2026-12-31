"""Evaluate replenishment exposure for one product under uncertain delivery."""


from random import Random


def _inventory(rng):
    daily = rng.randint(7, 20) + rng.randint(2, 11)
    stock = daily * rng.randint(1, 6) + rng.randrange(daily)
    reserved = rng.randint(0, min(stock, 2 * daily))
    target = daily * rng.randint(1, 3)
    return stock, reserved, daily, target


def _window(rng):
    promised = rng.choice((1, 2, 2, 3, 3, 4, 5))
    late = promised + rng.choice((1, 1, 1, 2, 2, 3, 4))
    on_time = rng.randrange(55, 96, 5)
    return promised, late, on_time, 100 - on_time


def _quote(rng):
    pack = rng.choice((6, 12, 12, 24))
    cartons = rng.randint(1, 144 // pack)
    units = cartons * pack
    unit_price = rng.randint(28, 44)
    if units >= 72:
        unit_price -= 3
    freight = 0 if units >= 120 else rng.choice((250, 350, 500))
    return cartons, pack, pack * unit_price, freight


def _formula():
    stock, reserved, daily, target = (("col", 0, k) for k in range(4))
    promised, late, on_time, delayed = (("col", 1, k) for k in range(4))
    cartons, pack, price, freight = (("col", 2, k) for k in range(4))
    supply = ("+", ("-", stock, reserved), ("*", cartons, pack))

    def exposure(day, percent):
        gap = ("-", supply, ("+", target, ("*", day, daily)))
        return ("*", percent, ("*", gap, gap))

    cost = ("+", ("*", cartons, price), freight)
    risk = ("+", exposure(promised, on_time), exposure(late, delayed))
    return ("+", ("*", 100, cost), risk)


def generate(seed, n):
    """Cross stock snapshots and delivery windows with a smaller quote book."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("expected 1 to 8192 snapshots")
    rng = Random(seed)
    inventory = tuple(_inventory(rng) for _ in range(n))
    windows = tuple(_window(rng) for _ in range(n))
    quotes = tuple(_quote(rng) for _ in range((n + 3) // 4))
    return (inventory, windows, quotes), _formula()
