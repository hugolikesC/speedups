"""Check explicit counts of common slots when assignments reuse a name.

A true swap preserves the intersection. Copying one range into both names
changes it. Rebinding the membership range affects the next test, while
rebinding the loop target overwrites its old value on every iteration.
The starting balance, result type and writes to a supplied list matter too.
"""


def balance(n, step=-2):
    slots = range(0, n, 1)
    other = range(n, 0, step)
    if len(slots) > len(other):
        [other, slots] = [slots, other]
    hits = -7
    for tick in slots:
        if tick in other:
            hits += 1
    return hits


def matches(n):
    slots = range(0, n, 2)
    other = range(1, n, 3)
    hits = 4
    for tick in slots:
        hits += tick in other
    return hits


def copied(n, step):
    slots = range(0, n, 2)
    other = range(1, n, step)
    if len(slots) > len(other):
        slots, other = other, other
    hits = 4
    for tick in slots:
        hits += tick in other
    return hits


def open_after_first(n):
    slots = range(0, n, 2)
    other = range(1, n, 3)
    hits = 4
    for tick in slots:
        if tick in other:
            hits, other = hits + 1, slots
    return hits


def counter_target(n):
    slots = range(0, n, 2)
    other = range(1, n, 3)
    hits = 4
    for hits in slots:
        if hits in other:
            hits += 1
    return hits


def range_target(n):
    slots = range(0, n, 2)
    other = range(1, n, 3)
    hits = 4
    for other in slots:
        hits += other in other
    return hits


def fractional_balance(n):
    slots = range(0, n, 2)
    other = range(1, n, 3)
    hits = 4.0
    for tick in slots:
        hits += tick in other
    return hits


def shared_balance(n, account):
    slots = range(0, n, 2)
    other = range(1, n, 3)
    for tick in slots:
        if tick in other:
            account[0] += 1
    return account[0]


def cases():
    return (
        (balance, (1180,), {}),
        (balance, (9,), {"step": -1}),
        (balance, (0,), {"step": 0}),
        (matches, (2160,), {}),
        (matches, (5,), {}),
        (copied, (2160, 3), {}),
        (copied, (16, 1), {}),
        (open_after_first, (2160,), {}),
        (open_after_first, (4,), {}),
        (counter_target, (2160,), {}),
        (counter_target, (0,), {}),
        (range_target, (1100,), {}),
        (range_target, (0,), {}),
        (fractional_balance, (2160,), {}),
        (shared_balance, (2160, [4]), {}),
        (shared_balance, (6,), {"account": [-2]}),
    )
