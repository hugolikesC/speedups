"""Restore a support desk's visible workflow from an ordered action log."""

from random import Random

_LABEL = "Support desk queue and case status after batch replies"

OPEN, DRAFT, CANCEL, HOLD, RECALL, SEND, FILE, TRANSFER = 0, 1, 2, 3, 4, 5, 6, 7
PAUSE, ACCEPT, GENERAL, DELIVERY, RETURNS = 8, 9, 10, 11, 12


def _table():
    # Columns are idle, reading, drafting, on hold and wrapping up.
    phases = (
        (1, 1, 1, 1, 1),  # open another case
        (0, 2, 2, 3, 4),  # draft a reply
        (0, 1, 1, 3, 4),  # cancel the draft
        (0, 3, 3, 3, 4),  # hold
        (0, 1, 2, 1, 4),  # recall a held case
        (0, 1, 4, 3, 4),  # send
        (0, 1, 2, 3, 0),  # finish wrap-up
        (0, 0, 0, 0, 4),  # transfer an active case
    )
    transitions = [bytes(5 * group + phase for group in range(6) for phase in rule)
                   for rule in phases]
    for offset in (5, 0):
        transitions.append(bytes(s // 10 * 10 + offset + s % 5 for s in range(30)))
    for queue in range(3):
        transitions.append(bytes(queue * 10 + s % 10 for s in range(30)))
    return tuple(transitions)


def cases(seed):
    draw = Random(seed).random
    reply = bytes((OPEN, DRAFT, SEND, FILE))
    triage = bytes((OPEN, TRANSFER))
    histories = []
    for _ in range(72):
        start = int(30 * draw())
        length = 640 + int(640 * draw())
        actions = bytearray()
        while len(actions) < length:
            routine = triage if draw() < 0.2 else reply
            actions.extend(routine * (8 + int(17 * draw())))

            # An exception between batches may need editing, a hold or a handoff.
            actions.append(OPEN)
            if draw() < 0.45:
                actions.extend((DRAFT, CANCEL))
            else:
                if draw() < 0.5:
                    actions.append(DRAFT)
                actions.extend((HOLD, RECALL))
            if draw() < 0.35:
                actions.append(TRANSFER)
            else:
                actions.extend((DRAFT, SEND, FILE))
            if draw() < 0.4:
                actions.append(PAUSE if draw() < 0.5 else ACCEPT)
            if draw() < 0.35:
                actions.append(GENERAL + int(3 * draw()))

        # The replay boundary may interrupt any action sequence.
        histories.append((start, bytes(actions[:length])))
    return {_LABEL: (_table(), tuple(histories))}


def special(label, table, histories):
    """Recover settings before the last case selection, then replay from it."""
    answers = []
    for state, events in histories:
        cut = events.rfind(OPEN)
        if cut > 0:
            routing = max(events.rfind(PAUSE, 0, cut), events.rfind(ACCEPT, 0, cut))
            queue = max(events.rfind(GENERAL, 0, cut), events.rfind(DELIVERY, 0, cut),
                        events.rfind(RETURNS, 0, cut))
            if routing >= 0:
                state = table[events[routing]][state]
            if queue >= 0:
                state = table[events[queue]][state]
            events = events[cut:]
        for event in events:
            state = table[event][state]
        answers.append(state)
    return tuple(answers)
