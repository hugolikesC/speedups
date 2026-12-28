"""Synthetic USB power meter captures and a direct range calculation."""

from random import Random


_LABEL = "USB power meter low and high readings since the last clear"
_TOP = 20
_CLEAR = 21


def _pack(low, high):
    """Reserve zero for the blank display, then group ranges by their maximum."""
    return 1 + high * (high + 1) // 2 + low


def _table():
    rows = []
    for sample in range(_TOP + 1):
        row = bytearray([_pack(sample, sample)])
        for high in range(_TOP + 1):
            for low in range(high + 1):
                row.append(_pack(min(low, sample), max(high, sample)))
        rows.append(bytes(row))
    rows.append(bytes(len(rows[0])))  # The clear button blanks every display.
    return tuple(rows)


def cases(seed):
    """Return independent short captures, some continuing an existing session."""
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    histories = []
    for _ in range(120):
        level = pick(_TOP + 1)
        initial = 0
        if pick(3):
            initial = _pack(max(0, level - pick(5)), min(_TOP, level + pick(5)))

        events = bytearray()
        for _ in range(280 + pick(121)):
            if pick(720) == 0:
                events.append(_CLEAR)
            if pick(60) == 0:
                level = pick(_TOP + 1)
            jitter = pick(10)
            sample = level + (jitter == 9) - (jitter == 0)
            events.append(max(0, min(_TOP, sample)))
        histories.append((initial, bytes(events)))
    return {_LABEL: (_table(), tuple(histories))}


def special(label, table, histories):
    """Evaluate the meter's table using the extrema of each surviving sample set."""
    clear = table[_CLEAR]
    answers = []
    for state, events in histories:
        last = events.rfind(_CLEAR)
        if last >= 0:
            state = clear[state]  # This row has the same result for every state.
            events = events[last + 1:]

        if len(events) <= 8:
            for sample in events:
                state = table[sample][state]
        else:
            # Membership in bytes searches for a single byte in native code.
            low = 0
            while low not in events:
                low += 1
            high = _TOP
            while high > low and high not in events:
                high -= 1
            state = table[high][table[low][state]]
        answers.append(state)
    return tuple(answers)
