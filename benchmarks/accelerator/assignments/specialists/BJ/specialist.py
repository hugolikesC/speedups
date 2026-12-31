"""Exact guide positions and accumulated clearances for a fixed linear ramp."""


def advance(state, ticks):
    left, right, shift, spread, ramp, half_width, left_total, right_total = state
    next_spread = spread + ticks * ramp
    # The last move uses the spread before the last ramp increment.
    endpoints = spread + next_spread - ramp
    outward = ticks * endpoints // 2
    sideways = ticks * shift

    # Each clearance is sampled after the move. The first outward move
    # contributes to all samples, the second to one fewer, and so on.
    triangular = ticks * (ticks + 1) // 2
    opening_sum = triangular * (endpoints + spread) // 3
    drift_sum = triangular * shift
    return (
        left + sideways - outward,
        right + sideways + outward,
        shift,
        next_spread,
        ramp,
        half_width,
        left_total + opening_sum - drift_sum - ticks * (left + half_width),
        right_total + opening_sum + drift_sum + ticks * (right - half_width),
    )
