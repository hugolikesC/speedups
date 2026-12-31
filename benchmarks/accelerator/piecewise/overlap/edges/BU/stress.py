"""Two separated pricing periods with one local adjustment."""


def cases():
    # Outside the closed gap [100, n-201] there are 100 early and
    # 200 late slots. The 56 slots from 20 through 75 are all early.
    n = 10**9
    left = ("*", ("if", ">", 1, -(100 + n - 201), 100 * (n - 201), -7, 2),
            ("if", "<=", 1, -95, 1500, 11, 3))
    first = 56 * (-7) * 11 + 244 * (-7) * 3 + (n - 300) * 2 * 3

    # Both tails include their endpoints. The open gap has 383 slots.
    # The open window (N-96, N-32) contains 63 of the last 128 slots.
    N = 10**15
    a, b = N - 512, N - 128
    c, d = N - 96, N - 32
    right = ("*", ("if", "<=", -1, a + b, -a * b, 1000000, -999999),
             ("if", ">", -1, c + d, -c * d, -1000000, 999999))
    second = ((N - 383 - 63) * 1000000 * 999999
              - 63 * 1000000**2 - 383 * 999999**2)

    # Half-integer roots leave m slots per tail and 2m in the gap.
    # The baseline charges cancel. One double root in the right tail
    # changes the multiplier from 20 to -5 at just that slot.
    m = 250000000001
    p, q, k = 2 * m - 1, 6 * m - 1, 3 * m + 1
    balance = ("*", ("if", ">=", 4, -2 * (p + q), p * q, 17, -17),
               ("if", "==", 1, -2 * k, k * k, -5, 20))
    third = 17 * (-5 - 20)
    return (("early", n, left, first), ("late", N, right, second),
            ("balance", 4 * m, balance, third))
