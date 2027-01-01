"""Six exact balances for a scoring rule that posts signed points each tick."""


def cases():
    # Two quiet ticks. The square equality excludes 0 and 2*pivot.
    # Before exclusions the score is 9*x**3 - 25*x**2 + 106*x + 33.
    n = 10**15 - 1
    pivot = 30_000_001
    end = 2 * pivot
    linear = n * (n - 1) // 2
    squares = linear * (2 * n - 1) // 3
    full = 9 * linear * linear - 25 * squares + 106 * linear + 33 * n
    omitted = 66 + end * (106 + end * (9 * end - 25))
    quiet = (
        "two quiet ticks",
        "sum((2*x-3)**3 + (x+4)**3 - (x-2)**2 for x in range(n) "
        "if (x-pivot)**2 != pivot**2)",
        {"n": n, "pivot": pivot},
        full - omitted,
    )

    # The two squares cancel to give edge <= x. Only the very last
    # tick earns points and the expanded score is x**3 + 15*x**2 + 21*x + 17.
    edge = 10**15 - 1
    finish = (
        "last tick tied",
        "sum((1-x)**3 + 2*(x+2)**3 if (x+1)**2 + edge <= x**2 + 3*x + 1 "
        "else idle for x in range(n))",
        {"n": edge + 1, "edge": edge, "idle": 0},
        17 + edge * (21 + edge * (15 + edge)),
    )

    # Every tick is a tie. The centered second difference of x**3 is 6*x.
    n = 10**12 + 39
    tied = (
        "identical quadratics",
        "sum((x+1)**3 + (x-1)**3 - 2*x**3 if (2*x-5)**2 + 20*x == 4*x**2 + 25 "
        "else -(2*x+3)**3 for x in range(n))",
        {"n": n},
        3 * n * (n - 1),
    )

    # Outside the single zero of the square, opposite offsets cancel.
    # The central award is the only contribution to the net balance.
    center = 63
    award = (
        "zero radius award",
        "sum((x-center)**3 - 4*(x-center) if (x-center)**2 > radius**2 "
        "else (x+1)**3 for x in range(n))",
        {"n": 2 * center + 1, "center": center, "radius": 0},
        64**3,
    )

    # A zero gain leaves an inclusive three-tick window. These ticks
    # post -8, 0 and 8 points, so this nonempty selection has zero sum.
    balanced = (
        "zero gain",
        "sum((x-6)**3 + (x-4)**3 for x in range(n) "
        "if gain*(2*x+3)**2 + 1 >= (x-5)**2)",
        {"n": 10**14 + 1, "gain": 0},
        0,
    )

    # Unary minus follows exponentiation. The strict test excludes
    # the tie at 38, leaving two debits at ticks 39 and 40.
    debits = (
        "negative squares",
        "sum((3-x)**3 - (x+1)**2*(x+4) for x in range(n) if -x**2 < -limit**2)",
        {"n": 41, "limit": 38},
        -(36**3 + 40**2 * 43 + 37**3 + 41**2 * 44),
    )
    return quiet, finish, tied, award, balanced, debits
