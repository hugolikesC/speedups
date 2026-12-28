"""Reconstruct an eight-bit layer mask after additive airbrush strokes."""

from random import Random


def cases(seed):
    random = Random(seed).random

    def draw(n):
        return int(n * random())

    table = tuple(
        bytes(min(255, max(0, alpha + sign * strength)) for alpha in range(256))
        for sign in (1, -1) for strength in range(1, 17)
    )
    # Positions are in eighths of a pixel. Start with a grainy feathered edge.
    centers = tuple((8 * x + 4, 8 * y + 4) for y in range(8) for x in range(8))
    initial = tuple(32 * x + draw(32) for _ in range(8) for x in range(8))
    traces = [bytearray() for _ in centers]
    radius2 = 40 * 40
    for _ in range(32):
        vertical, backward = draw(2), draw(2)
        mode = 16 * draw(2)
        start, end = draw(64), draw(64)
        p, q = 1 + draw(16), 1 + draw(16)
        for i in range(64):
            along = 63 - i if backward else i
            across = ((63 - i) * start + i * end + 31) // 63
            peak = ((63 - i) * p + i * q + 31) // 63
            x, y = (across, along) if vertical else (along, across)
            for (cx, cy), trace in zip(centers, traces):
                weight = radius2 - (cx - x) ** 2 - (cy - y) ** 2
                if weight > 0:
                    amount = (peak * weight + radius2 - 1) // radius2
                    trace.append(mode + amount - 1)
    histories = tuple((alpha, bytes(trace)) for alpha, trace in zip(initial, traces))
    return {"Replaying airbrush strokes on an eight-bit layer mask": (table, histories)}


def _finish(initial, events, shifts, ceiling):
    # After scanning a suffix, the possible outputs lie from highest to
    # ceiling + lowest. A step crossing the opposite limit fixes the answer.
    total = highest = lowest = 0
    for event in reversed(events):
        total += shifts[event]
        if total > highest:
            if total - lowest >= ceiling:
                return ceiling + lowest
            highest = total
        elif total < lowest:
            if highest - total >= ceiling:
                return highest
            lowest = total
    return min(ceiling + lowest, max(highest, initial + total))


def special(label, table, histories):
    """Extract signed amounts from the supplied clipped-addition table."""
    ceiling = len(table[0]) - 1
    shifts = tuple(row[0] + row[-1] - ceiling for row in table)
    return tuple(_finish(initial, events, shifts, ceiling)
                 for initial, events in histories)
