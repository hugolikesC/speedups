"""Reconstruct a scoreboard's possession clock from event log excerpts."""

from random import Random


FULL, SHORT, RETAIN = 11, 12, 13


def _table():
    pulses = tuple(bytes(max(0, t - elapsed) for t in range(241))
                   for elapsed in range(11))
    return pulses + (bytes([240]) * 241, bytes([140]) * 241,
                     bytes(max(t, 140) for t in range(241)))


def cases(seed):
    draw = Random(seed).random
    table = _table()

    def pick(n):
        return int(draw() * n)

    histories = []
    for _ in range(112):
        # Excerpts can begin in play, near the buzzer or after a fresh set.
        mode = pick(8)
        if mode == 0:
            initial = 0
        elif mode == 1:
            initial = 240
        elif mode == 2:
            initial = pick(11)
        elif mode == 3:
            initial = 240 - pick(11)
        else:
            initial = pick(241)
        size = 300 + pick(751)
        events = bytearray()
        remaining = initial
        while len(events) < size:
            # The controller can deliver several elapsed tenths in one update.
            run = min(remaining, 20 + pick(211))
            remaining -= run
            while run:
                pulse = 1 if pick(5) < 3 else 2 + pick(9)
                pulse = min(run, pulse)
                events.append(pulse)
                run -= pulse
            if not remaining or pick(5) == 0:
                events.extend(b"\x00" * (1 + pick(12)))
            outcome = pick(10)
            if not remaining or outcome < 7:
                event = FULL
            elif outcome < 9:
                event = SHORT
            else:
                event = RETAIN
            events.append(event)
            remaining = table[event][remaining]
        histories.append((initial, bytes(events[:size])))
    return {"basketball possession clock": (table, tuple(histories))}


def special(label, table, histories):
    full, short = table[FULL][0], table[SHORT][0]
    answers = []
    for initial, events in histories:
        start = events.rfind(FULL) + 1
        left = full if start else initial
        rebound = events.rfind(SHORT, start)
        if rebound >= 0:
            start = rebound + 1
            left = short

        floor = events.rfind(RETAIN, start)
        if floor >= 0:
            # Earlier minimum awards cannot contribute more than this last one.
            if left > short:
                before = events[start:floor]
                left -= sum(before) - RETAIN * before.count(RETAIN)
            left = max(left, short)
            start = floor + 1

        # Only elapsed tenths and zero-value holds remain.
        left -= sum(events[start:])
        answers.append(left if left > 0 else 0)
    return tuple(answers)
