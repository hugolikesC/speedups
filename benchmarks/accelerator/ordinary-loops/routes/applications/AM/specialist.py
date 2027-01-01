"""Count ink by extending the upper bound from left to right."""


def total(n, cell_drops, dot_drops):
    """Return the ink drops needed for labels below n, with label zero blank.

    When the bound grows from p to 10*p + d, each label below p gains
    ten extensions. Their prefixes cost ten times the previous total.
    Each group of suffixes uses ten cells and 45 dots. The partial group
    repeats prefix p for suffixes 0 through d - 1. Deduct one suffix cell
    for the blank leader, even when it falls in the first partial group.
    """
    if n < 2:
        return 0

    suffix_group = 10 * cell_drops + 45 * dot_drops
    prefix = prefix_cost = ink = 0
    for digit in map(int, str(n)):
        ink = 10 * ink + prefix * suffix_group - cell_drops
        ink += digit * (prefix_cost + cell_drops)
        ink += digit * (digit - 1) // 2 * dot_drops
        prefix_cost += cell_drops + digit * dot_drops
        prefix = 10 * prefix + digit
    return ink
