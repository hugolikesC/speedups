"""Choose the next task, desk, dispatch rank and time left for each open ticket."""

from random import Random


# [first reply or progress update][service plan][priority], in minutes.
_TARGETS = (
    ((240, 120, 60, 30), (120, 60, 30, 15)),
    ((480, 240, 120, 60), (240, 120, 60, 30)),
)


def compute(row):
    mode = row[2]
    now = row[1]
    if mode == 2:
        left = row[6] + 1440 - now
        action = 4 if row[8] == 2 else 2
        return action, 3, 2 if left <= 0 else 0, left
    if mode == 3:
        left = row[7] - now
        rank = 5 if left <= 0 else 4 if left <= 5 else 0
        return 3, row[5], rank, left

    priority = row[3]
    target = _TARGETS[mode][row[4]][priority]
    left = row[6] + target - now
    rank = 5 if left <= 0 else 4 if left <= 15 else priority + 1
    return mode, row[5], rank, left


def special(rows, requests):
    """Evaluate a whole feed in one pass with local variables for the fields."""
    targets = _TARGETS
    answers = []
    for _, now, mode, priority, plan, desk, anchor, booked, reminders in rows:
        if mode < 2:
            left = anchor + targets[mode][plan][priority] - now
            rank = 5 if left <= 0 else 4 if left <= 15 else priority + 1
        elif mode == 2:
            left = anchor + 1440 - now
            rank = 2 if left <= 0 else 0
            desk = 3
            if reminders == 2:
                mode = 4
        else:
            left = booked - now
            rank = 5 if left <= 0 else 4 if left <= 5 else 0
        answers.append((mode, desk, rank, left))
    return tuple(answers)


def _feed(pick, handover):
    size = 32 + pick(16)
    board = [None] * size
    rows = []
    number = 0
    turnover, rerate, contact = (3, 4, 3) if handover else (12, 15, 6)
    for tick in range(10 + pick(6)):
        now = 5 * tick
        for slot, old in enumerate(board):
            if old is None or pick(turnover) == 0:
                # A ticket entering this board can already have a history.
                number += 1
                ticket = number
                desk = pick(3)
                plan = int(pick(4) == 0)
                priority = pick(4) if handover else (0, 1, 1, 1, 1, 2, 2, 3)[pick(8)]
                mode = pick(4) if handover else (0, 0, 0, 1, 1, 1, 1, 2, 2, 3)[pick(10)]
                age_limit = (210, 420, 1800) if handover else (90, 240, 1500)
                anchor = now - pick(age_limit[mode]) if mode < 3 else 0
                booked = now + pick(80) - 15 if mode == 3 else 0
                reminders = pick(3) if mode == 2 else 0
            else:
                ticket, _, mode, priority, plan, desk, anchor, booked, reminders = old
                if pick(rerate) == 0:
                    priority = (priority + 1 + pick(3)) % 4
                if pick(contact) == 0 and (mode != 3 or now >= booked):
                    # An agent contacts the customer or the customer replies.
                    mode = 1 if mode >= 2 else (1, 1, 2, 3)[pick(4)]
                    anchor = now if mode != 3 else 0
                    booked = now + 5 + pick(56) if mode == 3 else 0
                    reminders = 0
            snapshot = (ticket, now, mode, priority, plan, desk, anchor, booked, reminders)
            board[slot] = snapshot
            rows.append(snapshot)
    return tuple(rows)


def cases(seed):
    random = Random(seed).random

    def pick(n):
        return int(n * random())

    return {'ordinary': (_feed(pick, False), ()), 'adverse': (_feed(pick, True), ())}
