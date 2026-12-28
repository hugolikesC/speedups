"""Final parcel status at each chute in a warehouse sorting bank."""

from random import Random


def _table():
    # Two bits per chute, starting with the least significant pair.
    rows = []
    for chute in range(4):
        shift = 2 * chute
        keep = 255 ^ (3 << shift)
        for status in range(4):
            rows.append(bytes((old & keep) | (status << shift) for old in range(256)))
    rows.append(bytes(256))  # The bank has been cleared.
    return tuple(rows)


def cases(seed):
    draw = Random(seed).random

    def pick(size):
        return int(draw() * size)

    def starting_status():
        r = pick(20)
        if r < 9:
            return 0
        if r < 14:
            return 1
        return 2 if r < 19 else 3

    histories = []
    for _ in range(120):
        status = [starting_status() for _ in range(4)]
        initial = sum(v << (2 * i) for i, v in enumerate(status))
        busy = pick(4)
        events = bytearray()
        for _ in range(280 + pick(120)):
            if pick(240) == 0:
                events.append(16)
                status = [0] * 4
                continue
            chute = busy if pick(4) == 0 else pick(4)
            value = status[chute]
            # A repeated scan can confirm an unchanged status.
            if pick(10) != 0:
                if value == 0:
                    value = 1
                elif value == 1:
                    value = 3 if pick(16) == 0 else 2
                elif value == 2:
                    value = 0
                else:
                    value = 0 if pick(3) == 0 else 2
            status[chute] = value
            events.append(4 * chute + value)
        histories.append((initial, bytes(events)))
    return {"Package tracking at a four-chute sorting bank": (_table(), tuple(histories))}


def special(label, table, histories):
    """Resolve the most recent report on each chute, including bank clears."""
    if not histories:
        return ()
    # Each output bit is either constant or copied from the same input bit.
    # Comparing the all-zero and all-one inputs identifies the copied bits.
    effects = tuple((row[0], row[0] ^ row[255]) for row in table)
    answers = []
    for initial, events in histories:
        needed = 255
        result = 0
        for event in reversed(events):
            written, copied = effects[event]
            result |= written & needed
            needed &= copied
            if not needed:
                break
        answers.append(result | (initial & needed))
    return tuple(answers)
