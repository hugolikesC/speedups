"""Recover a tracked parcel's location from sorter controller events."""

from random import Random


def _step(event, state):
    belt, slot = divmod(state, 64)
    if event < 4:
        if event % 2 == belt:
            slot = (slot + (1 if event < 2 else -1)) % 64
        return 64 * belt + slot
    if event == 4 and state == 0:
        return 64
    if event == 5 and state == 96:
        return 32
    return state


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    table = tuple(bytes(_step(code, s) for s in range(128)) for code in range(6))
    histories = []
    for _ in range(64):
        initial = pick(128)
        log = bytearray()
        for run in range(3 + pick(3)):
            if run:
                # A short interval of individual moves, reverse jogs and transfers.
                log.extend(pick(6) for _ in range(3 + pick(8)))
            # The independent drives run at ratios 1:1, 2:1 or 1:2.
            cycle = (b"\x00\x01", b"\x00\x01\x00", b"\x01\x00\x01")[pick(3)]
            log.extend(cycle * (88 + pick(57)))
        histories.append((initial, bytes(log)))
    return {"Tracking parcels on paired sorting belts": (table, tuple(histories))}


def special(label, table, histories):
    """Count net travel up to each possible departure from the current belt."""
    answers = []
    for state, events in histories:
        start = 0
        n = len(events)
        while start < n:
            belt = state >> 6
            transfer = 4 + belt
            stop = events.find(transfer, start)
            if stop < 0:
                stop = n
            if stop > start:
                net = events.count(belt, start, stop) - events.count(belt + 2, start, stop)
                state = (belt << 6) | ((state + net) & 63)
            if stop == n:
                break
            state = table[transfer][state]
            start = stop + 1
        answers.append(state)
    return tuple(answers)
