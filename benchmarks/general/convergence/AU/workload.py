"""Restore the four equipment indicators on a carton packing line."""

from random import Random


def _table():
    return tuple(
        bytes((state & ~(3 << shift)) | (mode << shift) for state in range(256))
        for shift in (0, 2, 4, 6)
        for mode in range(4)
    )


def cases(seed):
    random = Random(seed).random

    def draw(n):
        return int(random() * n)

    # Live refreshes, brief reconnects, and longer archive replays.
    lengths = [draw(13) for _ in range(40)]
    lengths.extend(24 + draw(217) for _ in range(24))
    lengths.extend(2048 + draw(4097) for _ in range(16))
    histories = []
    while lengths:
        size = lengths.pop(draw(len(lengths)))
        start = draw(10)
        initial = 85 if start < 6 else (0 if start < 8 else draw(256))
        modes = [(initial >> shift) & 3 for shift in (0, 2, 4, 6)]
        events = bytearray()
        for _ in range(size):
            source = draw(10)
            station = 0 if source < 4 else (1 if source < 7 else (2 if source < 9 else 3))
            # Status reports include periodic confirmations of the current mode.
            if draw(4) == 0:
                pick = draw(20)
                modes[station] = 1 if pick < 14 else (2 if pick < 17 else (3 if pick < 19 else 0))
            events.append(4 * station + modes[station])
        histories.append((initial, bytes(events)))
    return {"Restore equipment modes on a carton packing line": (_table(), tuple(histories))}


def special(label, table, histories):
    """Apply just the last absolute report for each independent station."""
    answers = []
    for state, events in histories:
        missing = 15
        for event in reversed(events):
            bit = 1 << (event >> 2)
            if missing & bit:
                state = table[event][state]
                missing ^= bit
                if not missing:
                    break
        answers.append(state)
    return tuple(answers)
