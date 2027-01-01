"""Exact controls for slopes with large common factors and partial offsets."""


def cases():
    rows = []
    g = 120_120_000_000_000
    n = 10**15

    # In each block of eight, 3*x - 8*y visits 0 through 7 once.
    # Increasing b from g-1 to g changes just the 7 to -1. The switch
    # at y = 3*early falls between full blocks for both offsets.
    blocks = n // 8
    early = 3 * blocks // 5
    error = ("-", ("*", 3, "x"), ("*", 8, "y"))
    expr = ("if", "y", "<", 0, 1, -3*early, error, ("*", error, error))
    rows.append(("One unit below the common factor", n, 3*g, g-1, 8*g,
                 expr, 28*early + 140*(blocks-early)))
    rows.append(("Exactly at the common factor", n, 3*g, g, 8*g,
                 expr, 20*early + 92*(blocks-early)))

    # After removing g the offset rounds down to -1. Each six-position
    # block j starts with -5*j-1 twice, then descends through -5*j-5.
    j = (n-4) // 6
    level = 5*j + 1
    weight = ("*", ("*", "x", "x"), "y")
    expr = ("if", "y", "==", 1, 2*level, level*level, weight, 0)
    answer = -level*((6*j)**2 + (6*j+1)**2)
    rows.append(("Double hit on the descending line", n-1, -5*g, -(g//7),
                 6*g, expr, answer))

    # floor((7*x-2)/3) visits 7*j-1, 7*j+1 and 7*j+4. Of the two
    # adjacent roots only the second replaces an ordinary x charge.
    length = 4*10**14 + 37
    j = 10**14
    k = 7*j
    expr = ("if", "y", "!=", 1, -2*k-1, k*(k+1), "x", ("*", -1, ("*", "y", "y")))
    answer = length*(length-1)//2 - (3*j+1) - (k+1)**2
    rows.append(("Skipped and attained adjacent roots", length, 7*g,
                 -g-2310, 3*g, expr, answer))

    # The slope is just above one. Subtracting x leaves ceil(x/q).
    # After position zero each level occurs q times, so whole bands
    # contribute a triangular sum and a sum of cubes.
    scale = 2*3*5*7*11
    q = 420_000_000_000
    last, limit = 2000, 1440
    units = ("-", "y", "x")
    extra = ("-", units, limit)
    expr = ("if", "x", ">", 0, 1, -q*limit,
            ("*", extra, ("*", extra, extra)), ("*", -1, units))
    count = last - limit
    answer = q*((count*(count+1)//2)**2 - limit*(limit+1)//2)
    rows.append(("Cubic charge after long plateaus", q*last+1, scale*(q+1),
                 scale*(q-1), scale*q, expr, answer))

    # The first 15 five-position blocks sum to -15*j-6 each.
    # In the other 14 blocks the residuals permute -2 through 2.
    scale = 210**2
    residual = ("+", ("*", 3, "x"), ("*", 5, "y"))
    expr = ("if", "x", ">=", 0, 1, -75, ("*", residual, residual), "y")
    answer = -15*(14*15//2) - 6*15 + 14*10
    rows.append(("Signed residuals across a short run", 145, -3*scale,
                 2*scale, 5*scale, expr, answer))
    return tuple(rows)
