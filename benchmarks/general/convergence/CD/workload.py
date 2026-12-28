"""Recover the possession clock display from a basketball practice log."""

from random import Random


_LABEL = "Basketball drill possession clock"
_TICK, _PLAY, _HOLD, _FULL, _SHORT, _PLUS, _MINUS = 0, 1, 2, 3, 4, 5, 6
_LIMIT = 120


def _step(event, state):
    # Zero is expired. Positive states are held or running tenths.
    if event == _FULL:
        return _LIMIT
    if event == _SHORT:
        return _LIMIT // 2
    if state > _LIMIT:
        if event == _TICK:
            return 0 if state == _LIMIT + 1 else state - 1
        if event == _HOLD:
            return state - _LIMIT
    elif state:
        if event == _PLAY:
            return state + _LIMIT
        if event == _PLUS:
            return min(state + 1, _LIMIT)
        if event == _MINUS:
            return state - 1
    return state


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    size = 2 * _LIMIT + 1
    table = tuple(bytes(_step(e, s) for s in range(size)) for e in range(7))
    histories = []
    for _ in range(24):
        # Capture a fixed number of messages, starting partway through a drill.
        length = 2300 + draw(1601)
        initial = draw(size)
        log = bytearray()
        if 0 < initial <= _LIMIT:
            log.extend(bytes(draw(25)))
            log.append(_PLAY)
        if initial:
            log.extend(bytes(1 + draw((initial - 1) % _LIMIT + 1)))

        while len(log) < length:
            log.append(_HOLD)
            log.extend(bytes(draw(16)))
            second_chance = draw(4) == 0
            log.append(_SHORT if second_chance else _FULL)
            log.append(_PLAY)
            ticks = 20 + draw(46) if second_chance else 35 + draw(91)
            if draw(5) == 0:
                # A whistle interrupts play. Clock pulses continue on hold.
                before = 5 + draw(ticks - 10)
                log.extend(bytes(before))
                ticks -= before
                log.append(_HOLD)
                log.extend(bytes(5 + draw(36)))
                correction = _PLUS if draw(2) else _MINUS
                log.extend(bytes([correction]) * draw(4))
                log.append(_PLAY)
            log.extend(bytes(ticks))

        histories.append((initial, bytes(log[:length])))
    return {_LABEL: (table, tuple(histories))}


def special(label, table, histories):
    """Replay the surviving controls, then apply trailing pulses together."""
    answers = []
    for state, events in histories:
        last = events.rfind(_FULL)
        short = events.rfind(_SHORT, last + 1)
        if short >= 0:
            last = short
        if last >= 0:
            state = table[events[last]][state]

        tail = events[last + 1:]
        controls = tail.rstrip(b'\x00')
        for event in controls:
            state = table[event][state]
            if not state:
                break
        if state > _LIMIT:
            state -= len(tail) - len(controls)
            if state <= _LIMIT:
                state = 0
        answers.append(state)
    return tuple(answers)
