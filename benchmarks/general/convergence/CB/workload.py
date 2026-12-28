"""Recover packing station display modes and carton fills from event logs."""

from random import Random


AUTO, REWORK, HOLD = 0, 1, 2
STROKE, ADD, REMOVE, CHANGE = 3, 4, 5, 6
CAPACITY = 12


def _next(event, state):
    mode, fill = divmod(state, CAPACITY + 1)
    if event <= HOLD:
        mode = event
    elif event == CHANGE:
        fill = 0
    elif (event == STROKE and mode == AUTO) or (event == ADD and mode == REWORK):
        fill = min(CAPACITY, fill + 1)
    elif event == REMOVE and mode == REWORK:
        fill = max(0, fill - 1)
    return mode * (CAPACITY + 1) + fill


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    states = range(3 * (CAPACITY + 1))
    table = tuple(bytes(_next(e, s) for s in states) for e in range(7))
    stroke = bytes((STROKE,))
    cycle = stroke * CAPACITY + bytes((CHANGE,))
    histories = []
    for _ in range(36):
        length = 1200 + pick(2001)
        initial = pick(len(states))
        mode, fill = divmod(initial, CAPACITY + 1)
        events = bytearray()
        if mode != AUTO:
            events.append(AUTO)
        events.extend(cycle[fill:])
        while len(events) < length:
            events.extend(cycle * (10 + pick(16)))
            # Pause partway through a carton. Line strokes continue on hold.
            fill = 1 + pick(CAPACITY - 1)
            events.extend(stroke * fill)
            events.append(HOLD)
            events.extend(stroke * pick(4))
            if pick(4):
                events.append(REWORK)
                for _ in range(1 + pick(6)):
                    if fill == CAPACITY or (fill and pick(2)):
                        events.append(REMOVE)
                        fill -= 1
                    else:
                        events.append(ADD)
                        fill += 1
            events.append(AUTO)
            events.extend(cycle[fill:])
        histories.append((initial, bytes(events[:length])))

    return {"Factory packing station mode and carton fill": (table, tuple(histories))}


def special(label, table, histories):
    result = []
    for initial, events in histories:
        state = initial
        change = events.rfind(CHANGE)
        if change >= 0:
            # The last replacement discarded the old fill but kept the mode.
            # Only a later selector can supersede one already found.
            select = events.rfind(AUTO, 0, change)
            candidate = events.rfind(REWORK, select + 1, change)
            if candidate >= 0:
                select = candidate
            candidate = events.rfind(HOLD, select + 1, change)
            if candidate >= 0:
                select = candidate
            state = table[CHANGE][initial] if select < 0 else table[events[select]][0]
            events = events[change + 1:]
        for event in events:
            state = table[event][state]
        result.append(state)
    return tuple(result)
