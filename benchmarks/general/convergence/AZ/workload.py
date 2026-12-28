"""Restore customer service desk indicators from chat and intake events."""

from random import Random


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    # Each pair of events sets and clears a single indicator.
    table = tuple(bytes(s | flag if on else s & ~flag for s in range(16))
                  for flag in (1, 2, 4, 8) for on in (True, False))

    def next_event(state):
        busy = state & 7
        if state & 8:
            # Current conversations may finish while intake is paused.
            if not busy or draw() >= 0.7:
                return 7
        elif draw() < 0.03:
            return 6
        elif not busy or (busy != 7 and draw() >= 0.55):
            # Route to the first free slot.
            if not (busy & 1):
                return 0
            return 2 if not (busy & 2) else 4
        # Any active conversation can finish next.
        options = [2 * i + 1 for i in range(3) if busy & (1 << i)]
        return options[pick(len(options))]

    def history(length):
        choice = pick(20)
        if choice < 14:
            start = 0
        elif choice < 17:
            start = 8
        else:
            start = 1 + pick(7)
        state = start
        events = bytearray()
        for _ in range(length):
            event = next_event(state)
            events.append(event)
            state = table[event][state]
        return start, bytes(events)

    logs = []
    for minimum, maximum in ((0, 8), (80, 240), (1600, 3400)):
        for _ in range(32):
            logs.append(history(minimum + pick(maximum - minimum + 1)))
    for i in range(len(logs) - 1, 0, -1):
        j = pick(i + 1)
        logs[i], logs[j] = logs[j], logs[i]
    return {"Restore customer service chat desks after reconnecting": (table, tuple(logs))}


def special(label, table, histories):
    """Resolve each indicator from its most recent assignment."""
    answers = []
    for state, events in histories:
        if len(events) < 32:
            for event in events:
                state = table[event][state]
        else:
            for on in (0, 2, 4, 6):
                last = events.rfind(on)
                # When no set exists, last + 1 starts at the first event.
                if events.find(on + 1, last + 1) >= 0:
                    state = table[on + 1][state]
                elif last >= 0:
                    state = table[on][state]
        answers.append(state)
    return tuple(answers)
