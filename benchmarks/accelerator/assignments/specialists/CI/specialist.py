"""Advance the two alternating frame jigs and the timber ledger exactly."""


def advance(state, ticks):
    length, following, pitch, kerf, balance, usable, loss = state
    frames = ticks // 2
    rise = frames * pitch
    # Count one strip per pair. The complete frames use two progressions.
    length_sum = frames * (length + following + rise - pitch)
    length += rise
    following += rise
    if ticks & 1:
        length_sum += length
        length, following = following, length + pitch

    made = 2 * length_sum
    waste = 2 * ticks * kerf
    return (length, following, pitch, kerf, balance - made - waste,
            usable + made, loss + waste)
