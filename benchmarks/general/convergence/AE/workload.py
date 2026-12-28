"""Reconstruct project credit balances for a shared rendering pool."""

from random import Random


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    balances = range(49)
    grant = bytes(min(48, b + 4) for b in balances)
    requests = tuple(bytes(b - cost if b >= cost else b for b in balances)
                     for cost in (1, 2, 4, 8, 16))
    table = (grant,) + requests
    histories = []
    for _ in range(12):
        opening = pick(49)
        local_hour = pick(168)
        activity = 3 + pick(3)
        background = 1 + pick(6)
        events = bytearray()
        for hour in range(120 * 24):
            week = (hour + local_hour) % 168
            staffed = week < 120 and 8 <= week % 24 < 18
            events.append(0)
            jobs = pick(activity) if staffed else int(pick(10) < background)
            for _ in range(jobs):
                events.append(1 + pick(5))
        histories.append((opening, bytes(events)))
    return {"Project quotas for a shared rendering pool": (table, tuple(histories))}


def special(label, table, histories):
    cap = len(table[0]) - 1
    grant = table[0][0]
    refill = bytes((cap + grant - 1) // grant)
    # A denied request spends less than its nominal cost.
    gain = (grant,) + tuple(row[cap] - cap for row in table[1:])
    answers = []
    for initial, events in histories:
        pos = events.rfind(refill)
        if pos < 0:
            state, start = initial, 0
        else:
            state, start = cap, pos + len(refill)

        # Also look for a mixed interval ending at full credit. Bound the
        # search effort when even the entire history might remain relevant.
        n = len(events)
        budget = (n - start) // 8
        if budget >= len(refill):
            end = n
            balance = 0
            for i in range(n - 1, n - budget - 1, -1):
                balance += gain[events[i]]
                if balance < 0:
                    balance = 0
                    end = i
                elif balance >= cap:
                    # Every suffix of events[i:end] has nonnegative gain.
                    state, start = cap, end
                    break

        for code in events[start:]:
            state = table[code][state]
        answers.append(state)
    return tuple(answers)
