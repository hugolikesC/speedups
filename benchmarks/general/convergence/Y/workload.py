"""Reconstruct the requested feed mode at the end of a packaging shift."""

from random import Random


_LEVELS = 6
_STEADY, _BACKLOG, _LOW = 0, 1, 2
_MANUAL, _AUTO = 3, 4
_UP, _DOWN = 5, 6


def _transition(event, state):
    manual, level = divmod(state, _LEVELS)
    if event == _MANUAL:
        return _LEVELS + level
    if event == _AUTO:
        return level
    if event == (_UP if manual else _BACKLOG):
        level = min(level + 1, _LEVELS - 1)
    elif event == (_DOWN if manual else _LOW):
        level = max(level - 1, 0)
    return manual * _LEVELS + level


def cases(seed):
    table = tuple(bytes(_transition(e, s) for s in range(2 * _LEVELS))
                  for e in range(7))
    draw = Random(seed).random
    histories = []
    for _ in range(12):
        manual = draw() < 0.25
        initial = manual * _LEVELS + int(draw() * _LEVELS)
        samples = 5040 + int(draw() * 1441)
        log = bytearray()
        pressure = _STEADY
        while len(log) < samples:
            span = 60 + int(draw() * 241) if manual else 480 + int(draw() * 961)
            for _ in range(min(span, samples - len(log))):
                p = draw()
                if pressure == _STEADY:
                    if p < 0.04:
                        pressure = _BACKLOG
                    elif p < 0.08:
                        pressure = _LOW
                elif p < 0.45:
                    pressure = _STEADY
                event = pressure
                if manual:
                    trim = draw()
                    if trim < 0.01:
                        event = _UP if trim < 0.005 else _DOWN
                log.append(event)
            if len(log) < samples:
                manual = not manual
                log.append(_MANUAL if manual else _AUTO)
        histories.append((initial, bytes(log)))
    return {"Packaging line feed mode at shift handover": (table, tuple(histories))}


def _handover(initial, events, levels):
    # The most recent selector fixes the final mode but preserves the level.
    manual = events.rfind(_MANUAL)
    auto = events.rfind(_AUTO)
    started_manual = initial >= levels
    held = manual > auto or (manual == auto and started_manual)
    base = levels if held else 0

    # The suffix already seen maps x to clamp(x + shift, low, high).
    shift = low = 0
    high = levels - 1
    end = len(events)
    while end:
        if held:
            switch, up, down = manual, _UP, _DOWN
        else:
            switch, up, down = auto, _BACKLOG, _LOW
        start = switch + 1
        rise = events.rfind(up, start, end)
        fall = events.rfind(down, start, end)
        # The two different event codes can share only the missing index -1.
        while rise != fall:
            if rise > fall:
                shift += 1
                if shift > low:
                    low = shift
                    if low == high:
                        return base + low
                rise = events.rfind(up, start, rise)
            else:
                shift -= 1
                if shift + levels - 1 < high:
                    high = shift + levels - 1
                    if low == high:
                        return base + high
                fall = events.rfind(down, start, fall)
        if switch <= 0:
            break
        end = switch
        if held:
            manual = events.rfind(_MANUAL, 0, end)
        else:
            auto = events.rfind(_AUTO, 0, end)
        held = manual > auto or (manual == auto and started_manual)

    return base + min(high, max(low, initial % levels + shift))


def special(label, table, histories):
    """Evaluate all histories for the two-mode, equal-width feed-level table."""
    levels = len(table[0]) // 2
    return tuple(_handover(start, events, levels) for start, events in histories)
