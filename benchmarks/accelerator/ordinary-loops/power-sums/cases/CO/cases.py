"""Check native Python value types at the polynomial shortcut boundary.

Boolean bounds are integers to range, but a false step is zero. A float
bound fails even when integral. Empty ranges can hide an invalid price
or inner bound. Opposite cells in a square grid cancel, yielding an int
or a float depending on whether a fractional price was actually used.
"""


def drift(start, stop, step, price):
    total = 7
    for position in range(start, stop, step):
        distance = position - start
        fourth = (distance**2)**2
        total += price * fourth**3
    return total


def imbalance(rows, columns, price):
    return sum(
        price * ((row - column)**3)**3
        for row in range(rows)
        for column in range(columns)
    )


def surcharge(n, price):
    # One extra factor takes this charge past degree twelve.
    total = 0
    for position in range(n):
        sixth = (position**3)**2
        total += price * sixth * sixth * position
    return total


def cases():
    top = 10**15
    return [
        (drift, (top - 1155, top, 3, 2), {}),
        (drift, (top, top - 1152, -3), {"price": True}),
        (drift, (False, 385, True, True), {}),
        (drift, (0, 385, False, 2), {}),
        (drift, (0, 385, 1.0, 2), {}),
        (drift, (None, 7, 1, 2), {}),
        (drift, (0, 385, 1, None), {}),
        (drift, (5, 5, 1, None), {}),
        (imbalance, (20, 20, 5), {}),
        (imbalance, (20, 20), {"price": 0.5}),
        (imbalance, (0, None, None), {}),
        (imbalance, (True, None, 5), {}),
        (imbalance, (385, False, None), {}),
        (imbalance, (20, 20.0, 2), {}),
        (imbalance, (True, 401, False), {}),
        (imbalance, (False, 8, 0.5), {}),
        (imbalance, (1, 2, 0.5), {}),
        (surcharge, (385, 3), {}),
        (surcharge, (385.0, 3), {}),
        (surcharge, (385,), {"price": False}),
    ]
