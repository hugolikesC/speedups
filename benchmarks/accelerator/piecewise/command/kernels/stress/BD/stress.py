"""Synthetic eighth-degree deviation costs at the maximum expression depth."""


def _eighth(y):
    result = y
    for _ in range(7):
        result = ("*", result, y)
    return result


def cases():
    # Central deviations use a powered score. Each outer shell has a flat cost.
    shell = ("*", 999983, ("-", "x", 31))
    for _ in range(3):
        shell = ("*", shell, shell)
    scale = 10**26
    for radius in range(13, 31):
        shell = ("if", "<=", scale, -62*scale, (961-radius*radius)*scale,
                 shell, radius * 9000)

    # Shifted Horner score with six sign reversals at pairs of exact roots.
    middle = 100001
    score = 1000000
    for i in range(8):
        score = ("+", ("*", score, ("-", "x", middle)), i - 999999)
    for distance in (1, 2, 3, 17, 509, 80000):
        weight = ("if", "==", 1, -2*middle, middle*middle-distance*distance,
                  -999999, 1000000)
        score = ("*", weight, score)

    # Near the deadline only thirteen samples use the full polynomial.
    end = 10**15
    late = _eighth(("-", "x", ("*", 1000, ("*", 1000000, 1000000))))
    for back in range(13, 26):
        start = end - back
        late = ("if", "<=", 1, -start-end, start*end, late, -back)

    # Compare two calibrations. Leading terms cancel except on isolated rebates.
    span = 10**12 + 39
    left = _eighth(("-", "x", 999983))
    for k in range(span-14, span):
        left = ("if", "!=", 1, -2*k, k*k, left, -1000000)
    change = ("-", left, _eighth(("-", "x", 999984)))

    return (("shell", 63, shell), ("score", 200000, score),
            ("deadline", end, late), ("change", span, change))
