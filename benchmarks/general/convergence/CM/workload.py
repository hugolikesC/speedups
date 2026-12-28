"""Reconstruct a carton station display from its event log."""

from random import Random


_MODES = 5
_MARK = 5
_CLEAR = 6


def _table():
    # Low digit is the live mode. The high digit is zero or marked mode + 1.
    states = range(_MODES * (_MODES + 1))
    reports = tuple(bytes(s - s % _MODES + mode for s in states)
                    for mode in range(_MODES))
    mark = bytes(s % _MODES + _MODES * (1 + s % _MODES) for s in states)
    clear = bytes(s % _MODES for s in states)
    return reports + (mark, clear)


def cases(seed):
    random = Random(seed).random

    def draw(n):
        return int(n * random())

    histories = []
    for _ in range(48):
        mode = draw(_MODES)
        saved = 1 + draw(_MODES) if draw(8) == 0 else 0
        initial = mode + _MODES * saved
        pending = saved != 0
        events = bytearray()
        for _ in range(1024 + draw(1280)):
            # A queued carton can enter positioning immediately after discharge.
            if mode == 4:
                mode = 0 if draw(4) == 0 else 1
            else:
                mode += 1
            events.append(mode)
            if draw(900) == 0:
                events.append(_MARK)
                pending = True
            elif pending and draw(120) == 0:
                events.append(_CLEAR)
                pending = False
        histories.append((initial, bytes(events)))
    return {'Carton station mode and pending frame review': (_table(), tuple(histories))}


def _mode_before(events, end, initial):
    while end:
        end -= 1
        code = events[end]
        if code < _MODES:
            return code
    return initial % _MODES


def special(label, table, histories):
    """Resolve the two display fields for this fixed station protocol."""
    answers = []
    for initial, events in histories:
        mark = events.rfind(_MARK)
        if events.find(_CLEAR, mark + 1) >= 0:
            saved = 0
        elif mark >= 0:
            saved = 1 + _mode_before(events, mark, initial)
        else:
            saved = initial // _MODES
        current = _mode_before(events, len(events), initial)
        answers.append(saved * _MODES + current)
    return tuple(answers)
