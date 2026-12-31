"""Advance the two alternating stitch increases with exact integer arithmetic."""


def advance(state, ticks):
    panel, border, now, following, formed, rows = state
    pairs = ticks // 2
    gain = pairs * (now + following)
    # Each increase counts on its own row and every subsequent row.
    formed += ticks * (panel + 2 * border) + (ticks - pairs) * (gain + now)
    if ticks & 1:
        return panel + gain + now, border, following, now, formed, rows + ticks
    return panel + gain, border, now, following, formed, rows + ticks
