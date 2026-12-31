"""Empty spans, large offsets and closely spaced rate changes."""


def _power(base, degree):
    result = base
    for _ in range(degree - 1):
        result = ("*", result, base)
    return result


def cases():
    n = 10**15
    limit = n * n
    debit = ("-", 0, _power(("+", "x", 1_000_000), 8))
    positive_offset = ("if", "!=", 1, -2*n, limit, debit, 1)
    negative_offset = ("if", "<=", 0, 1, -limit, _power(1_000_000, 8), -1)
    at_stop = ("if", "==", 1, -2*n, limit, -1_000_000, ("+", "x", 1))

    r, s = n - 2, n - 1
    eighth = _power("x", 8)
    signed = ("if", "==", 0, 1, -r, eighth, ("-", 0, eighth))
    adjacent = ("if", "<=", 1, -r-s, r*s, signed, 0)

    scale = 10**28
    narrow = ("if", ">", -scale, 18*scale, 1-81*scale, 11, -3)
    point = n - 8
    left = ("if", ">=", 0, n, -n*point, _power("x", 4), 0)
    right = ("if", "<", 0, n, -n*point-1, _power("x", 4), 0)

    a, b = n // 3, n - 7
    change = ("-", _power(("+", "x", 1), 8), eighth)
    middle = ("if", ">", -1, a+b, -a*b, change, 0)
    return (
        ("emptypositive", 0, positive_offset, 0),
        ("emptynegative", 0, negative_offset, 0),
        ("firstdebit", 1, positive_offset, -(10**48)),
        ("excluded", n, at_stop, n*(n+1)//2),
        ("adjacent", n, adjacent, r**8 - s**8),
        ("narrow", n - 1, narrow, 11 - 3*(n-2)),
        ("overlap", n - 2, ("*", left, right), point**8),
        ("telescoping", n - 3, middle, b**8 - (a+1)**8),
    )
