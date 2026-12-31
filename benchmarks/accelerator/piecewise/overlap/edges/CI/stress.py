"""Batch credits in cents when rate changes fall outside the billing run."""


def cases():
    # Four returnable trays per batch. The tests factor as (x+1)(x+2)
    # and -(x-p)(x-p-1). Both tests pass throughout the p batches.
    p = 1_000_000_007
    trays = ("*", ("if", ">", 1, 3, 2, 4, 8),
                  ("if", "<=", -1, 2*p + 1, -p*(p + 1), -13, 17))

    # The opening and closing overrides have double roots at -1 and q.
    # Neither date occurs. Five crates each earn a 31-cent credit.
    q = 10**15
    crates = ("*", ("if", "==", 1, 2, 1, 9, 5),
                   ("if", "!=", -1, 2*q, -q*q, -31, 23))

    # Put t = x*(r-1-x). The polynomials -t-1 and 2*t+1 change sign
    # between -1 and 0 and between r-1 and r. Even at the sampled ends
    # t is nonnegative, so both tests fail on all r batches.
    r = 999_999_999_999_989
    reels = ("*", ("if", ">=", 1, 1-r, -1, 12, 7),
                  ("if", "<=", -2, 2*(r-1), 1, 29, -19))

    return (
        ("trays", p, trays, p * 4 * -13),
        ("crates", q, crates, q * 5 * -31),
        ("reels", r, reels, r * 7 * -19),
    )
