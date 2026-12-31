"""Exact boundary cases for summing a polynomial over integer positions."""

from math import comb, factorial


def _product(items):
    if len(items) == 1:
        return items[0]
    split = len(items) // 2
    return ("*", _product(items[:split]), _product(items[split:]))


def _power(base, degree):
    return _product([base] * degree)


def _power_total(stop, degree):
    """Isolate each moment from the telescoping differences of powers."""
    totals = []
    for p in range(1, degree + 2):
        # Summing (x+1)**p - x**p gives stop**p. The coefficient of
        # x**(p-1) is p and every lower moment is already known.
        lower = sum(comb(p, j) * total for j, total in enumerate(totals))
        totals.append((stop**p - lower) // p)
    return totals[-1]


def cases():
    x, y = ("var", 0), ("var", 1)
    scale = 10**6
    limit = 10**15

    # A balanced 13-leaf product followed by 19 single factors has
    # 63 nodes and a longest path of 24 nodes.
    maximal = _product([x] * 9 + [-scale] * 4)
    for _ in range(19):
        maximal = ("*", maximal, -scale)
    maximal_total = (-scale)**23 * _power_total(limit, 9)

    odd_stop = limit - 1
    odd = _power(("+", ("*", 2, x), 1), 9)
    odd_total = _power_total(2 * odd_stop, 9) - 512 * _power_total(odd_stop, 9)

    # Opposite positions have opposite seventh powers, leaving one each.
    center = ("-", ("*", 2, x), ("*", scale, scale))
    mirror = ("+", _power(center, 7), 1)
    length = scale * scale + 1

    stop = 2**49 + 3
    difference = ("*", scale, ("-", _power(("-", x, 1), 9), _power(x, 9)))
    boundary = scale * (-1 - (stop - 1)**9)

    # The inner differences sum to (8*x)**7, including zero at x = 0.
    outer = 2**43 + 17
    nested = ("*", x, ("-", _power(("+", y, 1), 7), _power(y, 7)))
    nested_total = 8**7 * _power_total(outer, 8)

    return (
        ("empty constant", ((0,),), _power(-scale, 31), 0),
        ("signed origin", ((1,),), _power(("-", x, scale), 9), (-scale)**9),
        ("only tenth point", ((10,),), _product([("-", x, j) for j in range(9)]), factorial(9)),
        ("full tree", ((limit,),), maximal, maximal_total),
        ("odd ninth powers", ((odd_stop,),), odd, odd_total),
        ("mirror residual", ((length,),), mirror, length),
        ("signed telescope", ((stop,),), difference, boundary),
        ("eightfold inner", ((outer,), (0, 8)), nested, nested_total),
    )
