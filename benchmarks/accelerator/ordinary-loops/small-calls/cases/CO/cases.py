"""Work depends on bound defaults, signed endpoints and both grid dimensions.

A large unit price can accompany a short order. Positional-only names may
also appear in extra keyword options, while duplicate ordinary arguments
must fail. Empty ranges can leave a bad price unused.
"""


def printing(price=6, copies=385, setup=25, *, discount=0):
    return sum(price * (i + 1) + setup - discount for i in range(copies))


def shelves(rows=16, /, columns=24, *, base=4, spacing=2):
    total = 0
    for row in range(rows):
        for column in range(columns):
            total += base + spacing * (row + column)
    return total


def offsets(start=-192, stop=193, *, scale, bias=0):
    return sum(scale * tick**2 + bias for tick in range(start, stop))


def tickets(n, /, category="adult", *, adult=12, child=7):
    return sum(child if category == "child" else adult for i in range(n))


def packing(box, /, quantity=4, **fees):
    # The positional box is its purchase price. The optional box fee is per unit.
    return sum(box + fees.get("box", 0) for i in range(quantity))


def cases():
    return [
        (printing, (), {}),
        (printing, (3,), {"discount": 1}),
        (printing, (9, 383), {"setup": 2}),
        (printing, (10**12, 2), {}),
        (printing, (4, 1), {"copies": 385}),
        (printing, ("pending", 0), {}),
        (printing, ("pending", 1), {}),
        (shelves, (), {}),
        (shelves, (11,), {"columns": 35, "spacing": 1}),
        (shelves, (True, 384), {"base": False}),
        (shelves, (), {"rows": 20}),
        (offsets, (), {"scale": 1}),
        (offsets, (-191,), {"scale": 2, "bias": -1}),
        (offsets, (4, 4), {}),
        (offsets, (0, 1, 7), {}),
        (tickets, (385, "child"), {"child": 5}),
        (tickets, (True,), {"child": "pending"}),
        (tickets, ("3",), {}),
        (packing, (10,), {"box": 2}),
        (packing, (4, 500), {"box": True}),
    ]
