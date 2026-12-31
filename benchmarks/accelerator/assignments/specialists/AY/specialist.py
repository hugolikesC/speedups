"""Advance a printer log's two byte offsets and three rotating line widths."""


def advance(state, ticks):
    head, tail, first, second, third = state
    records, extra = divmod(ticks, 3)
    shift = records * (first + second + third + 6)
    if extra == 0:
        return head + shift, tail + shift, first, second, third
    if extra == 1:
        shift += 2
        return head + shift + first, tail + shift + second, second, third, first
    # Both two-line spans include the second payload and two CRLF pairs.
    shift += second + 4
    return head + shift + first, tail + shift + third, third, first, second
