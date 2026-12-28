"""Recover the final smoothed backlight level for each display session."""

from random import Random


def _level(pick):
    room = pick(10)
    if room < 2:
        return 8 + pick(16)
    if room < 9:
        return 32 + pick(64)
    return 160 + pick(80)


def _session(pick, length):
    initial = _level(pick)
    center = initial if pick(3) else _level(pick)
    samples = bytearray()
    for _ in range(length):
        change = pick(300)
        if change == 0:
            center = _level(pick)
        elif change <= 10:
            center = min(255, max(0, center + (1 if change <= 5 else -1)))
        reading = center + pick(3) - pick(3)
        samples.append(min(255, max(0, reading)))
    return initial, bytes(samples)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    table = tuple(bytes((s + event + 1) // 2 for s in range(256))
                  for event in range(256))
    lengths = [pick(13) for _ in range(40)]
    lengths.extend(30 + pick(451) for _ in range(20))
    lengths.extend(3000 + pick(7201) for _ in range(12))
    for i in range(len(lengths) - 1, 0, -1):
        j = pick(i + 1)
        lengths[i], lengths[j] = lengths[j], lengths[i]
    sessions = tuple(_session(pick, n) for n in lengths)
    return {"Display backlight smoothing across wake sessions": (table, sessions)}


def special(label, table, histories):
    answers = []
    for initial, events in histories:
        if len(events) < 8:
            state = initial
            for event in events:
                state = table[event][state]
            answers.append(state)
            continue

        # Eight rounded halvings produce (incoming + weighted) // 256.
        a, b, c, d, e, f, g, h = events[-8:]
        weighted = (255 + a + 2*b + 4*c + 8*d + 16*e + 32*f + 64*g + 128*h)
        # The incoming byte can increase the quotient by at most one.
        threshold = 256 - (weighted & 255)
        i = len(events) - 8
        while i and 0 < threshold < 256:
            i -= 1
            # The previous state must be at least this large to carry.
            threshold = 2 * threshold - events[i] - 1
        answers.append((weighted >> 8) + (initial >= threshold))
    return tuple(answers)
