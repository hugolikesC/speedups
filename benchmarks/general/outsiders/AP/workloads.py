"""Check proposed mixes of two stationery kits against one stock snapshot."""

from random import Random


def label():
    return (
        "Quote alternative carton splits for writing and drawing kits",
        "Check independent custom orders in individual kit quantities",
    )


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    # Components include shared supplies and items unique to each kit.
    writing_plan = 240 + draw(81)
    drawing_plan = 190 + draw(81)
    stock = []
    for _ in range(28):
        use = draw(6)
        a = 0 if use == 0 else 1 + draw(5)
        b = 0 if use == 1 else 1 + draw(5)
        budget = a * writing_plan + b * drawing_plan
        available = budget * (55 + draw(76)) // 100 + draw(9)
        stock.append((a, b, available))
    rules = tuple(stock)

    # A buyer fixes the number of cartons and considers eight nearby mixes.
    proposals = []
    for _ in range(48):
        cartons = 8 + draw(25)
        first = draw(cartons - 6)
        for writing in range(first, first + 8):
            proposals.append((12 * writing, 12 * (cartons - writing)))

    # Individual units from separate carts, still against the same inventory.
    carts = tuple((draw(211), 1 + draw(210)) for _ in range(384))
    return {
        "ordinary": ("clip", rules, tuple(proposals)),
        "adverse": ("clip", rules, carts),
    }


def _fits(rules, x, y):
    for a, b, available in rules:
        if a * x + b * y > available:
            return False
    return True


def special(payload):
    kind, rules, quotes = payload
    if kind != "clip":
        raise ValueError(kind)

    # Nonnegative consumption gives hard upper bounds on both axes.
    xmax = ymax = None
    for a, b, available in rules:
        if a < 0 or b < 0 or available < 0:
            return tuple(_fits(rules, x, y) for x, y in quotes)
        if a:
            limit = available // a
            if xmax is None or limit < xmax:
                xmax = limit
        if b:
            limit = available // b
            if ymax is None or limit < ymax:
                ymax = limit

    # A mixed rule can only bind inside the box if it excludes its far corner.
    active = tuple((a, b, c) for a, b, c in rules
                   if a and b and a * xmax + b * ymax > c)
    ceilings = {}
    result = []
    for x, y in quotes:
        if x < 0 or y < 0:
            result.append(_fits(rules, x, y))
        elif (xmax is not None and x > xmax) or (ymax is not None and y > ymax):
            result.append(False)
        elif not active:
            result.append(True)
        else:
            cap = ceilings.get(x)
            if cap is None:
                cap = ymax
                for a, b, c in active:
                    bound = (c - a * x) // b
                    if bound < cap:
                        cap = bound
                ceilings[x] = cap
            result.append(y <= cap)
    return tuple(result)
