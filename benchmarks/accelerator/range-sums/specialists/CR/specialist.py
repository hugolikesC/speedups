"""Exact board-seconds for the growing round-robin schedule."""


def solve(bounds, expr):
    weeks = bounds[0][0]
    if not weeks:
        return 0

    _, regular, extra = expr
    _, reset, paired = regular
    _, players, clock = paired
    _, start, growth = clock
    bonus = extra[1]
    first_game = reset + players * start + bonus
    triple_cost = 3 * players * growth[1] + bonus

    # Summing over weeks gives first_game * C(weeks+2, 3)
    # plus triple_cost * C(weeks+2, 4). Factor before dividing.
    factor = 4 * first_game + (weeks - 1) * triple_cost
    return weeks * (weeks + 1) * (weeks + 2) * factor // 24
