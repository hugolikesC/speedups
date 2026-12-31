"""Exact totals and departure order for alternating ferry crossings."""


def advance(state, ticks):
    next_m, opposite_m, shift_m, weekly_left_m = state
    distance = (ticks // 2) * (next_m + opposite_m)
    if ticks & 1:
        distance += next_m
        next_m, opposite_m = opposite_m, next_m
    return next_m, opposite_m, shift_m + distance, weekly_left_m - distance
