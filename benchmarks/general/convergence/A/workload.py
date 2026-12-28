"""Final page occupancy for fragments of a fixed-pitch document."""

from random import Random


def cases(seed):
    draw = Random(seed).random
    # Codes 0 through 11 stand for indivisible blocks of 1 through 12 lines.
    # Form feed (12) starts a new empty page.
    table = tuple(bytes(used + h if used + h <= 60 else h for used in range(61))
                  for h in range(1, 13)) + (bytes(61),)
    histories = []
    for _ in range(128):
        initial = 0 if draw() < 0.4 else 1 + int(60 * draw())
        events = bytearray()
        for _ in range(256 + int(193 * draw())):
            part = draw()
            if part < 0.005:
                events.append(12)
            elif part < 0.50:
                events.append(0)
            elif part < 0.94:
                events.append(1 + int(4 * draw()))
            else:
                events.append(5 + int(7 * draw()))
        histories.append((initial, bytes(events)))
    return {"Lines occupied on the last page of a report": (table, tuple(histories))}


def special(label, table, histories):
    """Only the final page occupancy matters after an explicit form feed."""
    answers = []
    for used, events in histories:
        cut = events.rfind(b"\f")
        if cut >= 0:
            used = 0
            events = events[cut + 1:]
        for code in events:
            used = table[code][used]
        answers.append(used)
    return tuple(answers)
