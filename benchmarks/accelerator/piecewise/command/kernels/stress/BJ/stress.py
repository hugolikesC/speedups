"""Quadratic rate changes just outside the first billable index."""


def cases():
    # Rounding both negative roots toward zero invents a fee at index zero.
    # The second window really does include zero, between -1/2 and 1/3.
    outside = ("if", "<=", 6, 5, 1, -70, 2)
    across = ("if", "<", 6, 1, -1, 17, ("+", 1, "x"))
    narrow = ("*", outside, across)

    # Both roots of x² + B*x + 1 are negative and irrational. Its larger
    # root lies between -2/B and -1/B. Changing +1 to -1 admits zero.
    b = 10**30
    ordinary = ("if", ">=", -1, -b, -1, 900, ("-", "x", 6))
    credit = ("if", ">=", -1, -b, 1, 37, 0)
    nearzero = ("-", ordinary, credit)

    # (n*x + 1)(x - n + 1) vanishes at -1/n and the final index.
    # The inner band between -1/n and 1/n singles out the first index.
    n = 10**15
    initial = ("if", "<=", n*n, 0, -1, -9, ("+", "x", 1))
    endpoints = ("if", "<", n, 1 - n*(n - 1), 1 - n, initial, -17)

    # Compare a double root at -1/m with the two distinct roots at
    # -1/m and -1/(m-1). The latter discriminant is exactly one.
    m = 10**15 - 1
    unit = ("if", "==", m*m, 2*m, 1, 11, ("+", "x", 3))
    square = ("*", unit, unit)
    fourth = ("*", square, square)
    fee = ("if", ">=", -m*(m - 1), 1 - 2*m, -1, 29, 0)
    adjacent = ("+", ("*", fourth, fourth), fee)

    return (("narrow", 13, narrow), ("nearzero", 199_999, nearzero),
            ("endpoints", n, endpoints), ("adjacent", 10**12 + 39, adjacent))
