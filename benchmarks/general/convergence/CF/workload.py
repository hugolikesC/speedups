"""Replay additive and subtractive airbrush dabs on an 8-bit selection mask."""

from random import Random


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    changes = tuple(range(1, 9)) + tuple(range(-1, -9, -1))
    table = tuple(bytes(max(0, min(255, x + d)) for x in range(256))
                  for d in changes)
    histories = []
    for _ in range(48 + draw(9)):
        initial = draw(256)
        events = bytearray()
        for _ in range(8 + draw(5)):
            tool = 8 * draw(2)
            # A steady flow in quarter units emits integer dabs. Four
            # emissions restore the fractional carry to its initial value.
            flow = 4 + draw(29)
            carry = draw(4)
            cycle = bytearray()
            for _ in range(4):
                amount, carry = divmod(flow + carry, 4)
                cycle.append(tool + amount - 1)
            length = 90 + draw(91)
            events.extend((cycle * ((length + 3) // 4))[:length])
            # Brief pressure changes as the stroke leaves this pixel.
            for _ in range(3 + draw(11)):
                events.append(tool + draw(8))
        histories.append((initial, bytes(events)))
    return {"raster-mask-airbrush": (table, tuple(histories))}


def _finish(initial, events, steps):
    # After the visited suffix the result is initial + shift, clipped
    # between peak and 255 + trough, until those bounds meet.
    shift = peak = trough = 0
    for event in reversed(events):
        shift += steps[event]
        if shift > peak:
            if shift - trough >= 255:
                return 255 + trough
            peak = shift
        elif shift < trough:
            if peak - shift >= 255:
                return peak
            trough = shift
    return min(255 + trough, max(peak, initial + shift))


def special(label, table, histories):
    # A positive step is visible at zero and a negative step at full coverage.
    steps = tuple(row[0] or row[255] - 255 for row in table)
    largest = max(map(abs, steps))
    answers = []
    for initial, events in histories:
        if len(events) * largest < 255:
            state = initial
            for event in events:
                state = table[event][state]
            answers.append(state)
        else:
            answers.append(_finish(initial, events, steps))
    return tuple(answers)
