"""Check walk initialization, argument binding and the order of table reads.

Python charges the old state in a simultaneous update and the new state
after a separate move. A negative index is relative to each table's length.
Unused bad charges are harmless. A missing index raises IndexError, while
adding None or subtracting a string from an integer raises TypeError.
An empty walk keeps the initializer and its exact type.
"""


def debit(links=(1, 2, 1), charges=(7, -4, 5), /, n=509, *, start=0):
    state = start
    total = -17
    for i in range(n):
        total -= charges[state]
        state = links[state]
    return total


def arrival(links, charges, *, n=512):
    total = +23
    state = +1
    for i in range(n):
        state = links[state]
        total += charges[state]
    return total


def simultaneous(links, charges, n=613, *, start=1):
    state = start
    total = 11
    for i in range(n):
        state, total = links[state], total + charges[state]
    return total


def last(links, charges, n=613):
    total = 11
    state = -1
    for i in range(n):
        total, state = total + charges[state], links[state]
    return total


def carry(links, charges, n, *, initial=False):
    state = 0
    total = initial
    for i in range(n):
        total += charges[state]
        state = links[state]
    return total


def cases():
    return (
        (debit, (), {}),
        (debit, (), {"start": 2, "n": 385}),
        (debit, (), {"charges": (1, 2, 3)}),  # Positional-only parameter.
        (debit, ((), ()), {"n": 0, "start": -7}),
        (debit, ((), ()), {}),
        (debit, ((1, 0), (3, "4")), {}),
        (debit, ([1, 0], [0.5, True]), {}),
        (arrival, ((2, 0, 2), (3, 100, -2)), {}),
        # The departure state needs no charge entry, even on a long walk.
        (arrival, ([0, 0], [9]), {"n": 507}),
        (arrival, ((0, 0), (3, None)), {}),
        (arrival, ((0, 1), (3, None)), {}),
        (arrival, ((0,), (3, 9)), {"n": 1}),
        (simultaneous, ((1, 0), (3, -7)), {}),
        (last, ((0, 0), (2, 4, 7)), {}),
        (carry, ([], [], 0), {}),
        (carry, ((0,), (2,), 600), {"initial": 0.5}),
    )
