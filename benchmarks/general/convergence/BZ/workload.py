"""Resume duplex typesetting after batches of parts catalog entries."""

from random import Random


_LINES = 48
_HEADING = 4
_BREAK = 5


def _advance(state, event):
    used = state % _LINES
    if event == _BREAK:
        # A fresh face already satisfies the break.
        return (state + (-used) % _LINES) % (2 * _LINES)
    height = 3 if event == _HEADING else event + 1
    space = int(event == _HEADING and used > 0)
    if used + space + height > _LINES:
        space = _LINES - used  # Discard the gap at the new top margin.
    return (state + space + height) % (2 * _LINES)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    table = tuple(bytes(_advance(s, e) for s in range(2 * _LINES))
                  for e in range(6))
    histories = []
    for _ in range(32 + pick(5)):
        initial = pick(2 * _LINES)
        events = bytearray()
        for group in range(9 + pick(5)):
            if group and pick(4) == 0:
                events.append(_BREAK)
            events.append(_HEADING)
            events.extend(b"\x00" * (116 + pick(160)))
            for _ in range(1 + pick(4)):
                events.append(1 + pick(3))  # Notes occupying two to four lines.
            events.append(1)  # A rule and the subtotal belong together.
        histories.append((initial, bytes(events)))
    return {"Duplex parts catalog pagination": (table, tuple(histories))}


def special(label, table, histories):
    period = len(table[0])
    answers = []
    for state, events in histories:
        blocks = events.translate(None, b"\x00")
        if 4 * len(blocks) >= len(events):
            for event in events:
                state = table[event][state]
        else:
            pos = 0
            for event in blocks:
                if events[pos] == 0:
                    # All bytes up to this next block are single-line rows.
                    end = events.find(event, pos)
                    state = (state + end - pos) % period
                    pos = end
                state = table[event][state]
                pos += 1
            state = (state + len(events) - pos) % period
        answers.append(state)
    return tuple(answers)
