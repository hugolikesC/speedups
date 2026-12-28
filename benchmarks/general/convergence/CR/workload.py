"""Recover the next message and callback seats from a service desk log."""

from random import Random


_MESSAGE, _CALLBACK, _PAIRED, _MESSAGE_SHIFT, _CALLBACK_SHIFT = 0, 1, 2, 3, 4
_MESSAGES = 8
_CALLBACKS = 5


def _transition(event, state):
    message, callback = divmod(state, _CALLBACKS)
    if event in (_MESSAGE, _PAIRED):
        message = (message + 1) % _MESSAGES
    elif event == _MESSAGE_SHIFT:
        message = 0
    if event in (_CALLBACK, _PAIRED):
        callback = (callback + 1) % _CALLBACKS
    elif event == _CALLBACK_SHIFT:
        callback = 0
    return message * _CALLBACKS + callback


def _history(pick):
    initial = pick(_MESSAGES * _CALLBACKS)
    paired = 2 + pick(5)
    messages = 48 + pick(23)
    # Each log starts partway through two independently staffed shifts.
    message_left = 1 + pick(1200)
    callback_left = 1 + pick(720)
    events = bytearray()
    for _ in range(1024 + pick(1025)):
        if not message_left:
            events.append(_MESSAGE_SHIFT)
            message_left = 850 + pick(451)
        if not callback_left:
            events.append(_CALLBACK_SHIFT)
            callback_left = 450 + pick(301)
        choice = pick(100)
        if choice < paired:
            events.append(_PAIRED)
            message_left -= 1
            callback_left -= 1
        elif choice < paired + messages:
            events.append(_MESSAGE)
            message_left -= 1
        else:
            events.append(_CALLBACK)
            callback_left -= 1
    return initial, bytes(events)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    table = tuple(bytes(_transition(event, state)
                        for state in range(_MESSAGES * _CALLBACKS))
                  for event in range(5))
    histories = tuple(_history(pick) for _ in range(32 + pick(17)))
    return {"service-desk-round-robin": (table, histories)}


def special(label, table, histories):
    """Use the two independent rotations of this fixed routing policy."""
    answers = []
    for initial, events in histories:
        m = events.rfind(_MESSAGE_SHIFT) + 1
        c = events.rfind(_CALLBACK_SHIFT) + 1
        message = 0 if m else initial // _CALLBACKS
        callback = 0 if c else initial % _CALLBACKS
        message += events.count(_MESSAGE, m) + events.count(_PAIRED, m)
        callback += events.count(_CALLBACK, c) + events.count(_PAIRED, c)
        answers.append((message % _MESSAGES) * _CALLBACKS + callback % _CALLBACKS)
    return tuple(answers)
