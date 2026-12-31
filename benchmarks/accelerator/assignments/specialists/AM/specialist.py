"""Advance the alternating auditorium seat rows with two arithmetic sums."""


def advance(state, ticks):
    left, right, add_left, add_right, placed_left, placed_right = state
    pairs, odd = divmod(ticks, 2)
    growth = pairs * (add_left + add_right)
    # Both wings share the contribution from all preceding complete pairs.
    shared = growth * (pairs - 1 + odd)
    placed_left += ticks * left + pairs * add_left + shared
    placed_right += ticks * right + pairs * add_right + shared
    if odd:
        left += add_left
        right += add_right
        add_left, add_right = add_right, add_left
    return left + growth, right + growth, add_left, add_right, placed_left, placed_right
