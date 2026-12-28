"""Budget a pantry top-up for each alternative recipe line."""

from math import gcd
from random import Random


# Small weight in grams, small price in cents, large weight, large price.
_PACKS = (
    (400, 119, 1000, 245),  # flour
    (300, 145, 750, 289),   # rice
    (375, 225, 1000, 499),  # oats
    (150, 235, 400, 545),   # almonds
    (125, 175, 350, 419),   # cocoa
    (200, 99, 500, 209),    # breadcrumbs
    (175, 205, 450, 459),   # dried fruit
    (250, 159, 600, 335),   # polenta
)


def label():
    return "Recipe pantry top-up quotes"


def _minimum(need, small, p, large, q):
    """Minimum cents to cover a positive need, in common weight units."""
    full = (need - 1) // large + 1
    best = full * q
    # 'large' small packs can be exchanged for 'small' large packs.
    for count in range(max(0, full - small), full):
        rest = need - count * large
        cost = count * q + ((rest - 1) // small + 1) * p
        if cost < best:
            best = cost
    return best


def score(item):
    """Exact purchase cost for this line before rounding the budget."""
    stock = (item >> 3) & 4095
    base = 1 + ((item >> 15) & 15)
    servings = 1 + ((item >> 19) & 63)
    grams = item >> 25
    short = grams * servings - stock * base
    if short <= 0:
        return 0
    s, p, b, q = _PACKS[item & 7]
    unit = gcd(s, b)
    need = (short - 1) // (base * unit) + 1
    return _minimum(need, s // unit, p, b // unit, q)


def post(value):
    """Round the line budget up to a multiple of 25 cents."""
    return ((value + 24) // 25) * 25


def _prices(s, p, b, q):
    unit = gcd(s, b)
    small, large = s // unit, b // unit
    # Above this quantity an optimal purchase must include a large pack.
    limit = (large - 1) * small
    costs = [0]
    for d in range(1, limit + 1):
        a = p + costs[d - small] if d > small else p
        z = q + costs[d - large] if d > large else q
        costs.append(min(a, z))
    return unit, limit, large, q, costs, tuple(map(post, costs))


def special(payload):
    """Build exact finite price tables once for this job, then stream frames."""
    _, frames = payload
    prices = tuple(_prices(*offer) for offer in _PACKS)
    output = []
    for _, items in frames:
        quotes = []
        for item in items:
            base = 1 + ((item >> 15) & 15)
            short = (item >> 25) * (1 + ((item >> 19) & 63)) - ((item >> 3) & 4095) * base
            if short <= 0:
                quotes.append(0)
                continue
            unit, limit, large, q, costs, rounded = prices[item & 7]
            need = (short - 1) // (base * unit) + 1
            if need <= limit:
                quotes.append(rounded[need])
            else:
                packs = (need - limit - 1) // large + 1
                quotes.append(post(packs * q + costs[need - packs * large]))
        output.append(tuple(quotes))
    return tuple(output)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    # Ingredient-specific ranges for the printed amount per portion.
    ranges = ((25, 130), (45, 110), (25, 95), (10, 50),
              (5, 25), (10, 75), (10, 75), (35, 100))
    yields = (2, 3, 4, 6, 8, 10, 12)

    def line():
        ingredient = pick(len(ranges))
        low, high = ranges[ingredient]
        base = yields[pick(len(yields))]
        grams = low * base + pick((high - low) * base + 1)
        return ingredient, base, grams

    def request(recipe, servings, stock):
        ingredient, base, grams = recipe
        return (ingredient | (stock << 3) | ((base - 1) << 15)
                | ((servings - 1) << 19) | (grams << 25))

    # A portion slider updates the same recipe collection against one pantry.
    pantry = tuple(pick(3 * high + 1) for _, high in ranges)
    book = tuple(line() for _ in range(224))
    ordinary = []
    for servings in range(2, 20):
        items = tuple(request(r, servings, pantry[r[0]]) for r in book)
        ordinary.append(((), items))

    # A bulk planning view combines saved quotes with individual stock levels.
    adverse = []
    for _ in range(18):
        items = tuple(request(line(), 24 + pick(41), pick(1501)) for _ in range(224))
        adverse.append(((), items))
    return {"ordinary": ((), tuple(ordinary)), "adverse": ((), tuple(adverse))}
