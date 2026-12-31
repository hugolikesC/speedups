"""Independent conditional factors and exact totals for their products."""


def _product(factors):
    if len(factors) == 1:
        return factors[0]
    split = len(factors) // 2
    return "*", _product(factors[:split]), _product(factors[split:])


def _squares(stop):
    return (stop - 1) * stop * (2 * stop - 1) // 6


def cases():
    n = 10**15
    a, m, b = n-11, n-5, n-1
    left = ("if", "<=", 1, -a-m, a*m, ("+", "x", 3), 0)
    right = ("if", ">=", -1, m+b, -m*b, ("-", "x", 2), 0)

    # These two open half-lines overlap only between consecutive integers.
    k = n + 1
    early = ("if", "<", 0, k, 1-k*b, 19, 0)
    late = ("if", ">", 0, k, 2-k*b, -31, 0)

    h = n // 5
    first = ("if", "<=", 1, 1-4*h, h*(3*h-1), 2, -3)
    second = ("if", ">=", -1, 6*h-1, -2*h*(4*h-1), 5, 7)

    length = n - 17
    p, q = length // 3, 2 * length // 3
    neg = ("-", 0, "x")
    factor_a = ("if", ">=", 0, 1, -p, neg, "x")
    factor_b = ("if", "<", 1, 0, -q*q, "x", neg)
    signed_sum = _squares(length) - 2 * (_squares(q) - _squares(p))

    size = n - 1
    u, v, w = size - 6, size - 4, size - 2
    rebate = ("if", "==", 1, -u-v, u*v, 9, -1)
    rate = ("if", "!=", 1, -v-w, v*w, 4, -2)

    # Alternating threshold order in the two subtrees forces a full merge.
    count = n - 24
    order = (*range(1, 25, 2), *range(2, 25, 2))
    tiers = _product(tuple(("if", "<=", 0, -n, n*(count-j), -2, 1) for j in order))

    fourth = _product(("x",) * 4)
    raised = _product((("+", "x", 1),) * 4)
    spikes = ("if", "==", 1, -u-w, u*w, fourth, 0)
    price = ("if", "<", 0, 1, -v, raised, ("-", 0, fourth))

    zero = ("if", "==", 0, 0, 0, -13, 4)
    origin = ("if", ">", -(10**30), 0, 1, 17, 0)
    return (
        ("meeting", n, ("*", left, right), (m+3)*(m-2)),
        ("gap", n, ("*", early, late), 0),
        ("fifths", n, ("*", first, second), -33*h),
        ("signs", length, ("*", factor_a, factor_b), signed_sum),
        ("shared", size, ("*", rebate, rate), -4*(size-3) + 36 - 18 + 2),
        ("ladder", count, tiers, count-24 + 2*(4**12-1)//3),
        ("spikes", size, ("*", spikes, price), (u*(u+1))**4 - w**8),
        ("origin", 1, ("*", zero, origin), -221),
    )
