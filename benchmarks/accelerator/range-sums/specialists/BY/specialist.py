"""Total patch cable in millimetres for a square wall of panels."""


def solve(bounds, expr):
    n = bounds[0][0]
    if n < 2:
        return 0

    # The wall has n tiers of n panels. Each cable has two vertical leads.
    drop = expr[1][2]
    last = n - 1
    mean_vertical = 2 * drop[1] + last * drop[2][1]
    # Three times the mean separation is n + 1. Leave the division until
    # after multiplying by the number of cables to keep every term exact.
    triple_mean = 3 * mean_vertical + (n + 1) * expr[2][1]
    return n * n * last * triple_mean // 6
