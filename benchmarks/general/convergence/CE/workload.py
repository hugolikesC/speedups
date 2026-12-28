"""Recover the checkout count and unfinished scan at a skate rental counter."""

from random import Random


_CAPACITY = 72
_CONFIRM, _ISSUE, _RETURN, _VOID = 0, 1, 2, 3
_ISSUED = b"\x01\x00"
_RETURNED = b"\x02\x00"


def _table():
    # State = 3 * pairs on loan + pending scan (0, 1 or 2).
    confirmed = []
    for out in range(_CAPACITY + 1):
        confirmed.extend((3 * out, 3 * min(out + 1, _CAPACITY), 3 * max(out - 1, 0)))
    issue = bytes(3 * out + 1 for out in range(_CAPACITY + 1) for _ in range(3))
    receive = bytes(3 * out + 2 for out in range(_CAPACITY + 1) for _ in range(3))
    void = bytes(3 * out for out in range(_CAPACITY + 1) for _ in range(3))
    return bytes(confirmed), issue, receive, void


def cases(seed):
    random = Random(seed).random

    def draw(n):
        return int(random() * n)

    def history():
        out = 7 + draw(10)
        pending = 1 + draw(2) if draw(4) == 0 else 0
        initial = 3 * out + pending
        log = bytearray()
        if pending:
            log.append(_CONFIRM)
            out += 1 if pending == _ISSUE else -1

        for batch in range(32 + draw(8)):
            # Roster pickups and returns alternate. Some pairs stay out.
            if batch % 2 == 0:
                target = 47 + draw(18)
                log.extend(_ISSUED * (target - out))
            else:
                target = 7 + draw(10)
                log.extend(_RETURNED * (out - target))
            out = target

            # Walk-up requests between groups include rescans and cancellations.
            for _ in range(2 + draw(4)):
                if draw(5) == 0:
                    log.append(1 + draw(2))
                direction = 1 + draw(2)
                log.append(direction)
                if draw(7) == 0:
                    log.append(_VOID)
                else:
                    log.append(_CONFIRM)
                    out += 1 if direction == _ISSUE else -1

        if draw(4) == 0:
            log.append(1 + draw(2))
        return initial, bytes(log)

    histories = tuple(history() for _ in range(24))
    return {"Group skate rentals and returns at a rink": (_table(), histories)}


def special(label, table, histories):
    """Count consecutive confirmed moves of one direction, ignoring void scans."""
    capacity = len(table[0]) // 3 - 1
    answers = []
    for initial, events in histories:
        size = len(events)
        if size < 16:
            state = initial
            for event in events:
                state = table[event][state]
            answers.append(state)
            continue

        # Only a leading confirmation can consume a pending scan from initial.
        state = table[_CONFIRM][initial] if events[0] == _CONFIRM else initial
        out = state // 3
        start = 0
        while start < size:
            # Until a confirmed return, every completed move is an issue.
            turn = events.find(_RETURNED, start)
            if turn < 0:
                turn = size
            out += events.count(_ISSUED, start, turn)
            if out > capacity:
                out = capacity
            if turn == size:
                break

            # Include the return at turn, then stop before the next issue.
            start = events.find(_ISSUED, turn + 2)
            if start < 0:
                start = size
            out -= events.count(_RETURNED, turn, start)
            if out < 0:
                out = 0

        # The last button alone determines whether a scan remains pending.
        answers.append(3 * out + table[events[-1]][0])
    return tuple(answers)
