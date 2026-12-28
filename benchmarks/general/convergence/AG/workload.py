"""Recover the last reported parcel presence at eight sorting chutes."""

from random import Random


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    # An absolute sensor report changes just the addressed chute.
    clear = tuple(bytes(s & ~(1 << i) for s in range(256)) for i in range(8))
    occupied = tuple(bytes(s | (1 << i) for s in range(256)) for i in range(8))
    table = clear + occupied

    histories = []
    for bank in range(12):
        # Each group of four banks keeps one chute in reserve.
        reserve = pick(8) if bank % 4 == 3 else None
        traffic = []
        for i in range(8):
            if i != reserve:
                traffic.extend([i] * (1 + pick(8)))

        initial = pick(256)
        state = initial
        events = bytearray()
        for _ in range(4096 + pick(2049)):
            i = traffic[pick(len(traffic))]
            state ^= 1 << i
            event = i + 8 if state & (1 << i) else i
            events.append(event)
            if pick(32) == 0:
                events.append(event)  # Retransmission of the same reading.
        histories.append((initial, bytes(events)))
    return {'Parcel presence at eight sorting chutes': (table, tuple(histories))}


def special(label, table, histories):
    """Check only whether the last change to each initial bit still stands."""
    answers = []
    for initial, events in histories:
        state = initial
        for i in range(8):
            # The event that would change this bit from its initial value.
            change = i if initial & (1 << i) else i + 8
            pos = events.rfind(change)
            if pos >= 0 and events.find(change ^ 8, pos + 1) < 0:
                state = table[change][state]
        answers.append(state)
    return tuple(answers)
