"""Check when a temporary price is read relative to its reassignment.

An earlier quote may survive through an alias, carry into the next order,
or raise an exception even if a later assignment discards its value.
A conditional update may also change the sign of the running balance.
"""


def quoted(n, cutoff, base, rebate):
    balance = 19
    for i in range(n):
        units = i + 1
        price = base - rebate if units >= cutoff else base
        balance += units * price
    return balance


def revised(n, cutoff, base, rebate):
    balance = 19
    for i in range(n):
        price = base + i
        original = price
        price = price - rebate if price >= cutoff else price
        price = price * (i + 1)
        balance += original + price
    return balance


def returns(n, cutoff, base, rebate):
    balance = 3
    for i in range(n):
        price = base + i
        units = i + 1
        if units * price > cutoff:
            price = price - rebate
        else:
            price = price + rebate
        balance -= units * price
    return balance


def adjustments(n, cutoff, base, rebate):
    balance = 0
    for i in range(n):
        amount = base * (i + 1)
        if amount <= cutoff:
            balance += amount
        else:
            balance -= rebate
    return balance


def last_quote(n, cutoff, base, rebate):
    balance = 0
    for i in range(n):
        if i < cutoff:
            price = base - i * rebate
        balance += price
    return balance


def discarded(n, cutoff, base, rebate):
    balance = 0
    for i in range(n):
        price = base
        price += rebate
        price = i if i < cutoff else -i
        balance += price
    return balance


def cases():
    for fn in (quoted, revised, returns, adjustments, last_quote):
        for args in (
            (0, None, None, None),
            (1, 1, 1, 2),
            (6, 0, -3, -2),
            (9, 12, 2.5, 0.5),
            (401, 200, 4, 3),
            (512, 20, -5, 7),
        ):
            yield fn, args, {}
        yield fn, (4, 100, 5), {"rebate": None}
        yield fn, (True, 2, 7), {"rebate": False}
    yield quoted, (3.0, 1, 8, 2), {}
    yield revised, (6, 7, 4, None), {}
    yield discarded, (405, 190, 13, -2), {}
    yield discarded, (0, 2, None, 1), {}
    yield discarded, (3, 2, None, 1), {}
    yield discarded, (4, 2, [7], [1, 3]), {}
