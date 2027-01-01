"""Check pack pricing with argument binding, signed costs and noninteger inputs.

An empty loop skips division but still multiplies the total. An occupied loop
updates the running quantity even on its last visit. A loop target can also
rebind a parameter that the final multiplication uses.
"""


def cartons(n, initial, growth, step, price, padding=0):
    current = initial
    packs = 0
    for batch in range(n):
        packs += (current + padding) // step
        current += growth
    return packs * price


def declining(n, initial, /, loss=2, *, price, step=8):
    current = initial
    packs = 0
    for batch in range(n):
        packs += current // step
        current -= loss
    return packs * price - 17


def advance_first(n, initial, growth, step, price):
    current = initial
    packs = 0
    for batch in range(n):
        current += growth
        packs += current // step
    return packs * price


def rebound_price(n, initial, growth, step, price):
    current = initial
    packs = 0
    for price in range(n):
        packs += current // step
        current += growth
    return packs * price


def cases():
    return [
        (cartons, (385, 0, 5, 12, 37), {}),
        (cartons, (), dict(price=999983, padding=6, step=7, initial=9, growth=2, n=521)),
        (cartons, (615, 13, 11, 9), dict(price=2**80 + 13)),
        (declining, (513, 1050), dict(price=10**15 - 1)),
        (declining, (419, 56, 3), dict(step=5, price=-(2**65 + 1))),
        # Positional-only, missing, extra and duplicate arguments.
        (declining, (), dict(n=510, initial=1000, price=2)),
        (declining, (510, 1000), {}),
        (declining, (510, 1000, 1, 4), dict(price=6)),
        (cartons, (400, 1, 1, 9, 3), dict(price=4)),
        # A float can break range or change the type of the floor result.
        (cartons, (420.0, 3, 2, 8, 5), {}),
        (cartons, (420, 3, 2, 8.0, 5), {}),
        (cartons, (401, 1, 1, 400, "ab"), {}),
        (cartons, (400, 2, 1, True, False), {}),
        (cartons, (389, 5, 2, -7, 3), {}),
        # The length determines which errors are observable.
        (cartons, (0, 2, None, 0, 9), {}),
        (cartons, (500, 2, None, 0, 9), {}),
        (cartons, (1, 4, None, 2, 8), {}),
        (cartons, (0, 2, 3, 0, None), {}),
        (cartons, (410, 2, 3, 5, 0), dict(padding=None)),
        # These two functions change the order or binding of an update.
        (advance_first, (501, 0, 3, 5, 17), {}),
        (rebound_price, (505, 7, 2, 9, 81), {}),
        (rebound_price, (0, 7, 2, 9, None), {}),
    ]
