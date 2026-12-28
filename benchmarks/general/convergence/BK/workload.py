"""Reconstruct the next assignment slots in a customer service desk."""

from random import Random


_LABEL = "Next chat email and callback assignments after shift handovers"
_CHAT = 0
_EMAIL = 1
_CALLBACK = 2
_HANDOVER = 3


def _transitions():
    chat_next = bytearray()
    mail_next = bytearray()
    call_next = bytearray()
    for call in range(3):
        for mail in range(5):
            for chat in range(8):
                chat_next.append(40 * call + 8 * mail + (chat + 1) % 8)
                mail_next.append(40 * call + 8 * ((mail + 1) % 5) + chat)
                call_next.append(40 * ((call + 1) % 3) + 8 * mail + chat)
    return bytes(chat_next), bytes(mail_next), bytes(call_next), bytes(120)


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    histories = []
    for _ in range(64):
        initial = draw(120)
        remaining = 512 + draw(1281)
        # A log extract can start partway through a shift.
        until_change = 1 + draw(900 + draw(601))
        events = bytearray()
        while remaining:
            size = min(remaining, until_change)
            chat_share, mail_end = ((0.46, 0.80), (0.54, 0.84), (0.64, 0.88))[draw(3)]
            for _ in range(size):
                p = rng.random()
                events.append(_CHAT if p < chat_share else _EMAIL if p < mail_end else _CALLBACK)
            remaining -= size
            if remaining:
                events.append(_HANDOVER)
                until_change = 900 + draw(601)
        histories.append((initial, bytes(events)))
    return {_LABEL: (_transitions(), tuple(histories))}


def special(label, table, histories):
    """Count assignments by channel since the most recent roster change."""
    results = []
    reset_state = table[_HANDOVER][0]
    for state, events in histories:
        start = events.rfind(_HANDOVER) + 1
        if start:
            state = reset_state
        mail = events.count(_EMAIL, start)
        call = events.count(_CALLBACK, start)
        chat = len(events) - start - mail - call
        next_chat = (state + chat) % 8
        next_mail = (state // 8 + mail) % 5
        next_call = (state // 40 + call) % 3
        results.append(40 * next_call + 8 * next_mail + next_chat)
    return tuple(results)
