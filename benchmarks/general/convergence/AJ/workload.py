"""Recover the carrier at a factory transfer gate and the indexing mode."""

from random import Random


_CARRIERS = 24


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    n = _CARRIERS
    advance = bytes((i + 1) % n for i in range(n)) + bytes(
        n + (i - 1) % n for i in range(n)
    )
    reverse = bytes(range(n, 2 * n)) + bytes(range(n))
    histories = []
    for _ in range(32):
        initial = pick(2 * n)
        length = 1400 + pick(1201)
        events = bytearray()
        while len(events) < length:
            events.extend(b"\x00" * (48 + pick(193)))
            events.append(1)
            if pick(5):
                # Back up to revisit a few carriers, then resume the old mode.
                events.extend(b"\x00" * (1 + pick(5)))
                events.append(1)
        histories.append((initial, bytes(events[:length])))
    return {"Reversible factory carrier indexing": ((advance, reverse), tuple(histories))}


def special(label, table, histories):
    """Accumulate signed travel relative to the initial indexing direction."""
    n = len(table[0]) // 2
    answers = []
    for initial, events in histories:
        runs = events.split(b"\x01")
        reversals = len(runs) - 1
        opposite = sum(map(len, runs[1::2]))
        displacement = len(events) - reversals - 2 * opposite
        mode, carrier = divmod(initial, n)
        carrier += -displacement if mode else displacement
        final_mode = mode ^ (reversals & 1)
        answers.append(final_mode * n + carrier % n)
    return tuple(answers)
