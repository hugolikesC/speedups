"""Recover the next service desk and whether a callback reminder is due."""

from random import Random


_LABEL = "Service desk rotation and callback reminders"
_DESKS = 6
_LEVELS = 4
_LIVE = 0
_CALLBACK = 1
_SKIP = 2
_HANDOVER = 3


def _table():
    live, callbacks, skips = [], [], []
    for desk in range(_DESKS):
        base = ((desk + 1) % _DESKS) * _LEVELS
        for count in range(_LEVELS):
            live.append(base + min(count + 1, _LEVELS - 1))
            callbacks.append(base)
            skips.append(base + count)
    handover = bytes(_DESKS * _LEVELS)
    return bytes(live), bytes(callbacks), bytes(skips), handover


def cases(seed):
    rng = Random(seed)
    histories = []
    for _ in range(120):
        initial = int(rng.random() * (_DESKS * _LEVELS))
        count = initial % _LEVELS
        events = bytearray()
        for _ in range(280 + int(rng.random() * 121)):
            roll = int(rng.random() * 1000)
            if roll < 5:
                events.append(_HANDOVER)
                count = 0
            elif roll < 80:
                events.append(_SKIP)
            elif roll < (680 if count == _LEVELS - 1 else 200):
                events.append(_CALLBACK)
                count = 0
            else:
                events.append(_LIVE)
                count = min(count + 1, _LEVELS - 1)
        histories.append((initial, bytes(events)))
    return {_LABEL: (_table(), tuple(histories))}


def special(label, table, histories):
    """Compute each component from its own relevant part of the raw log."""
    restarted = table[_HANDOVER][0]
    answers = []
    for initial, events in histories:
        start = events.rfind(_HANDOVER) + 1
        state = restarted if start else initial
        # Every event after the last handover advances the desk once.
        desk = (state // _LEVELS + len(events) - start) % _DESKS
        callback = events.rfind(_CALLBACK, start)
        if callback < 0:
            count = state % _LEVELS + events.count(_LIVE, start)
        else:
            count = events.count(_LIVE, callback + 1)
        answers.append(desk * _LEVELS + (count if count < _LEVELS else _LEVELS - 1))
    return tuple(answers)
