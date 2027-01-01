"""Whole units under sign changes, exact boundaries and flat schedules."""


def _examples(size):
    # A debit is one tick beyond a whole unit. Two negations preserve
    # its sign, so the floor is -2. Reversing the debit then credits
    # twice the squared run number for each run numbered 1 through size.
    debit = (
        "Reversed debit",
        "sum(-((x + 1)**2 * ((-(-debit))//unit)) for x in range(n))",
        {"n": size, "debit": -size, "unit": size - 1},
        size * (size + 1) * (2 * size + 1) // 3,
    )

    # Two counters advance at the same rate. Their difference is always
    # -9 parts, exactly -3 boxes. Adjusted cube sides are 3 through n+2.
    # The sum of the first k cubes is the square of the kth triangular
    # number. Remove 1**3 and 2**3 from that prefix.
    n = size - 7
    counters = (
        "Synchronized counters",
        "sum((x - ((step*x - (step*x + gap))//box))**3 for x in range(n))",
        {"n": n, "step": size, "gap": 9, "box": 3},
        ((n + 2) * (n + 3) // 2) ** 2 - 9,
    )

    # The time code is -1 until the final tick, when it becomes zero.
    # Negation applies after squaring. The score is -(x+1) on every
    # earlier tick, hence the negative sum of 1 through size-1.
    boundary = (
        "Last tick at zero",
        "sum(-((-(edge - x))//span)**2 + x * ((-(edge - x))//span) for x in range(n))",
        {"n": size, "edge": size - 1, "span": size},
        -(size * (size - 1) // 2),
    )

    # In this reverse scan the tick numerator descends from -1 through
    # -span inclusive. Every page code is -1 even at the exact endpoint.
    # Each adjusted position therefore contributes 4*(x-1) points.
    span = 73
    reverse = (
        "One reverse page",
        "sum((1 - ((-(x - (-1)))//span))**2 * (x + ((-(x - (-1)))//span)) for x in range(n))",
        {"n": span, "span": span},
        4 * (span * (span - 1) // 2 - span),
    )

    # For x=2k and x=2k+1 the rounded pair number is -k-1. Remaining
    # steps to the next pair boundary are 2 and 1, worth 8 and 1 points
    # after cubing. An odd-length run ends with the first of the pair.
    ticks = 41
    pairs = (
        "Steps to the next pair",
        "sum((-x - 2 * ((-(x + 1))//2))**3 for x in range(n))",
        {"n": ticks},
        9 * (ticks // 2) + 8 * (ticks % 2),
    )

    # The grant falls just short of one unit. Its floor is zero, so the
    # square multiplier is one and each order retains its x+1 points.
    orders = 23
    grant = (
        "Partial grant",
        "sum((x + 1) * (1 + ((+(-(-grant)))//unit))**2 for x in range(n))",
        {"n": orders, "grant": size - 1, "unit": size},
        orders * (orders + 1) // 2,
    )
    return debit, counters, boundary, reverse, pairs, grant


def cases():
    return _examples(10**15)
