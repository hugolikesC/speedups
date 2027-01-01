"""Total small-order fees for a hardware shop replenishing boxes of screws.

Week x starts at zero. Order size, price per box and the supplier's minimum
order value all rise each week. Below the minimum, dispatch costs a fixed
fee plus handling per box. At or above it, dispatch is free. Money is in cents.
"""

from random import Random


_SOURCE = (
    "sum(fee + handling * (boxes + extra * x) for x in range(n) "
    "if (boxes + extra * x) * (price + rise * x) < minimum + step * x)"
)


def generate(seed, n, h):
    rng = Random(seed)
    boxes = rng.randint(6, 24)
    extra = rng.randint(1, 3)
    price = rng.randint(250, 790)
    rise = rng.randint(1, 4)
    step = rng.choice((25, 50, 75))

    # Choose the first week of free dispatch. Order value gains more
    # than a dollar per week on the minimum, so rounding the initial
    # minimum down to whole dollars preserves that first week.
    week = max(1, n * rng.randint(3, 7) // 10)
    value = (boxes + extra * week) * (price + rise * week)
    minimum = (value - step * week) // 100 * 100
    return _SOURCE, {
        "n": n,
        "boxes": boxes,
        "extra": extra,
        "price": price,
        "rise": rise,
        "minimum": minimum,
        "step": step,
        "fee": rng.randint(300, 900),
        "handling": rng.randint(10, 45),
    }


def direct(params):
    boxes, extra = params["boxes"], params["extra"]
    price, rise = params["price"], params["rise"]
    minimum, step = params["minimum"], params["step"]
    fee, handling = params["fee"], params["handling"]
    total = 0
    for _ in range(params["n"]):
        if boxes * price < minimum:
            total += fee + boxes * handling
        boxes += extra
        price += rise
        minimum += step
    return total
