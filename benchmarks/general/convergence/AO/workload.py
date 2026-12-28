"""Recover the next chat and email teams from completed dispatch logs."""

from random import Random


_CHAT = 8
_EMAIL = 6
_LABEL = "Customer service round-robin dispatch"


def cases(seed):
    rng = Random(seed)
    # State order is email team first, then chat team within each group.
    chat = bytes(e * _CHAT + (c + 1) % _CHAT
                 for e in range(_EMAIL) for c in range(_CHAT))
    email = bytes(((e + 1) % _EMAIL) * _CHAT + c
                  for e in range(_EMAIL) for c in range(_CHAT))
    table = (chat, email)

    # Opening inbox backlog, peak live traffic, afternoon and closing.
    # Each entry gives the minimum volume, variation and chat share.
    shifts = ((300, 150, 0.22), (700, 400, 0.78),
              (650, 300, 0.60), (250, 200, 0.33))
    histories = []
    for _ in range(32):
        initial = int(rng.random() * (_CHAT * _EMAIL))
        log = bytearray()
        for base, variation, share in shifts:
            count = base + int(rng.random() * (variation + 1))
            for _ in range(count):
                log.append(0 if rng.random() < share else 1)
        histories.append((initial, bytes(log)))
    return {_LABEL: (table, tuple(histories))}


def special(label, table, histories):
    # A single email dispatch from state zero advances one complete
    # row of chat positions in the state encoding.
    width = table[1][0]
    height = len(table[0]) // width
    answers = []
    for initial, events in histories:
        email, chat = divmod(initial, width)
        chats = events.count(0)
        emails = len(events) - chats
        answers.append(((email + emails) % height) * width + (chat + chats) % width)
    return tuple(answers)
