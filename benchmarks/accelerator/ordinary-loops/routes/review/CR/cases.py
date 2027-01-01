"""A defaulted argument can be a range bound, a table or an arithmetic term.

Python binds arguments before the loop, so bad calls fail even at zero
length. A range reads its start before rebinding the same name. A float
fee stays a float, and a local called sum hides the builtin even if the
generator is empty. Table defaults charge the old stop before moving.
"""


def shuttle(n=599, start=1, /, links=(1, 2, 0), *, fares=(4, -9, 7)):
    balance = 17
    stop = start
    for i in range(n):
        stop, balance = links[stop], balance - fares[stop]
    return balance


def slots(first=1050, /, step=-2, *, last=-3, scale=7, shift=5):
    value = -1
    for first in range(first, last, step):
        value += (first - shift) * scale
    return value


def labels(*, base=7, unit, n=518, offset=-2):
    fees = 3
    for serial in range(n):
        current = serial
        while current:
            current, digit = divmod(current, base)
            fees += unit * digit + offset
    return fees


def tier(n, /, fee=2.5, *, change=250, late=-4):
    cost = 1
    for tick in range(n):
        if tick < change:
            rate = fee
        else:
            rate = late
        cost += rate * tick
    return cost


def windows(count=701, /, modulus=11, *, cutoff=3, sum=9):
    result = 0
    for i in range(count):
        if i % modulus < cutoff:
            result += sum - i
    return result


def hidden_sum(n, /, *, sum=0):
    return sum(i * i for i in range(n))


def cases():
    return (
        (shuttle, (), {}),
        (shuttle, (5, 0), {"fares": [10, 2], "links": [1, 0]}),
        (shuttle, (0,), {"start": 0}),
        (slots, (), {}),
        (slots, (-87,), {"scale": -3, "last": 1505, "step": 3}),
        (slots, (0, 0), {"last": 0}),
        (labels, (), {"unit": 5}),
        (labels, (), {"n": 8, "offset": 0, "unit": -3, "base": 2}),
        (labels, (), {"n": 0}),
        (tier, (550,), {}),
        (tier, (550, 6), {"change": 549}),
        (tier, (601,), {"fee": None, "change": 0}),
        (windows, (), {}),
        (windows, (734, 5), {"sum": -7, "cutoff": 4}),
        (hidden_sum, (0,), {}),
        (hidden_sum, (701,), {"sum": 1}),
    )
