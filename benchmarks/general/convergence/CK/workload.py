"""Recover the next typesetting position in a duplex product catalog."""

from random import Random


_COLUMN = 56
_PAGE = 2 * _COLUMN
_SPREAD = 2 * _PAGE
_FLOW = b"\x01\x02\x03"


def _table():
    slots = range(_SPREAD)
    return (
        bytes((s + (-s) % _COLUMN) % _SPREAD for s in slots),
        bytes((s + 1) % _SPREAD for s in slots),
        bytes((s + 2) % _SPREAD for s in slots),
        bytes((s + 3) % _SPREAD for s in slots),
        bytes((s + (-s) % _PAGE) % _SPREAD for s in slots),
        bytes(_SPREAD),
        bytes((s + 2 + (s % _COLUMN == _COLUMN - 1)) % _SPREAD for s in slots),
    )


def cases(seed):
    random = Random(seed).random

    def pick(n):
        return int(random() * n)

    histories = []
    for _ in range(40):
        initial = pick(_SPREAD)
        events = bytearray()
        for _ in range(30 + pick(20)):
            # Section starts range from inline headings to major divisions.
            style = pick(24)
            if style == 0:
                events.append(5)
            elif style < 4:
                events.append(4)
            elif style < 8:
                events.append(0)
            events.append(6)
            for _ in range(27 + pick(26)):
                length = pick(10)
                events.append(1 if length < 6 else 2 if length < 9 else 3)
        histories.append((initial, bytes(events)))
    return {"two-column-catalog-pagination": (_table(), tuple(histories))}


def special(label, table, histories):
    answers = []
    for state, events in histories:
        # Opening a fresh spread fixes both page side and column.
        cut = events.rfind(5) + 1
        if cut:
            state = table[5][state]
            events = events[cut:]

        controls = events.translate(None, _FLOW)
        if len(controls) * 8 >= len(events):
            for code in events:
                state = table[code][state]
        else:
            # Body event codes are their own advances in printed lines.
            pos = 0
            for code in controls:
                end = events.index(code, pos)
                if end > pos:
                    state = (state + sum(events[pos:end])) % _SPREAD
                state = table[code][state]
                pos = end + 1
            state = (state + sum(events[pos:])) % _SPREAD
        answers.append(state)
    return tuple(answers)
