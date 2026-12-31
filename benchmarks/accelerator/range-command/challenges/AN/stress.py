"""Large fixed multipliers in nested range totals."""


def cases():
    n = 10**15
    # Sum of ninth powers up to n-1 for a weighted calibration sweep.
    ninths = (2*n**10 - 10*n**9 + 15*n**8 - 14*n**6 + 10*n**4 - 3*n**2) // 20
    batches = n - 1
    fourths = ((batches-1) * batches * (2*batches-1)
               * (3*batches*batches - 3*batches - 1) // 30)

    # Count the small layout independently by walking its actual lines.
    lines = 0
    for a in range(3):
        for b in range(a + 1):
            for c in range(2*b + 1):
                for d in range(a + c + 1):
                    for e in range(8*(a+b+c+d) + 1):
                        lines += 999983*(a+c) - 1000000*(e-d)

    # Only the second root dispatch has children. For each c, the last
    # two levels contribute sum(32*d^2 - 4*d) over d below 8*c.
    dispatches = 0
    for b in range(8):
        for c in range(8*b):
            length = 8*c
            dispatches += (32*length*(length-1)*(2*length-1)//6
                           - 2*length*(length-1))

    limit = 10**12 + 33
    return (
        (
            "empty-shelves",
            "sum(1000000 * (a+b+c+d+1) for a in range(3) for b in range(8*a+1)"
            " for c in range(1) for d in range(8*c))",
            {},
            0,
        ),
        (
            "balanced-slots",
            "sum(scale * (b-4*a) + fee for a in range(n) for b in range(8*a+1))",
            {"scale": 1000000, "fee": 9973, "n": n},
            9973*n*(4*n-3),
        ),
        (
            "calibration",
            "sum(999983*a*a*a*a*a*a*a*a for a in range(n) for b in range(8*a))",
            {"n": n},
            8*999983*ninths,
        ),
        (
            "four-pools",
            "sum(factor*factor*factor*factor for a in range(batches)"
            " for b in range(8*a) for c in range(8*a) for d in range(8*a) for e in range(8*a))",
            {"factor": 1000000, "batches": batches},
            10**24 * 8**4 * fourths,
        ),
        (
            "output-lines",
            "sum(-1000000*(e-d)+999983*(a+c) for a in range(3) for b in range(a+1)"
            " for c in range(2*b+1) for d in range(a+c+1) for e in range(8*a+8*b+8*c+8*d+1))",
            {},
            lines,
        ),
        (
            "gap-penalty",
            "sum(-1000000*(a-b)*(a-b) for a in range(n) for b in range(n)"
            " for c in range(8*a+8*b+n))",
            {"n": n},
            -1000000 * (9*n-8) * n*n * (n*n-1) // 6,
        ),
        (
            "dispatch-tree",
            "sum(rate*e for a in range(2) for b in range(8*a) for c in range(8*b)"
            " for d in range(8*c) for e in range(8*d))",
            {"rate": 500000},
            500000 * dispatches,
        ),
        (
            "increments",
            "sum(1000000*weight*weight*weight*((x+1)*(x+1)*(x+1)*(x+1)-x*x*x*x)"
            " for x in range(limit))",
            {"weight": -999999, "limit": limit},
            1000000 * (-999999)**3 * limit**4,
        ),
    )
