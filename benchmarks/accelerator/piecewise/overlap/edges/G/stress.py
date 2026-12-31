"""Pairs of rate windows sharing exactly one billable index."""


def cases():
    # Closed windows [0, k] and [k, 2k] share the changeover at k.
    # Each has k exclusive slots. The shared slot costs 7 * 5.
    k = 500_000_000
    handoff = ("*", ("if", "<=", 1, -k, 0, 7, -3),
               ("if", ">=", -1, 3*k, -2*k*k, 5, 2))
    first = 14*k + 35 - 15*k

    # Open windows (m, 2m + 1/2) and (2m - 1/2, 3m).
    # Each covers m integers including 2m. Exactly 2m + 2 lie outside both.
    m = 10**14
    stagger = ("*", ("if", "<", 2, -6*m-1, m*(4*m+1), -8, 3),
               ("if", "<", 2, 1-10*m, 3*m*(4*m-1), 4, -2))
    second = (16 + 12)*(m-1) - 32 - 6*(2*m+2)

    # The two endpoint fees apply at {0, h} and {h-1, h}.
    # Only h pays both. The other n-3 ordinary slots each cost 7 * 13.
    n = 10**15
    h = n - 1
    closing = ("*", ("if", "==", 1, -h, 0, -11, 7),
               ("if", "<=", 1, 1-2*h, h*(h-1), -5, 13))
    third = -143 - 35 + 55 + 91*(n-3)

    return (
        ("handoff", 2*k+1, handoff, first),
        ("stagger", 4*m+1, stagger, second),
        ("closing", n, closing, third),
    )
