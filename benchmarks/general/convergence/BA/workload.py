"""Reconcile page credits on shared color printing accounts."""

from random import Random


_LABEL = "Daily color printing credits for shared project accounts"
_CAP = 120
_GRANT = 24


def _history(pick, days):
    rate = 20 + pick(21)
    # Light users tend to carry unused credits, heavy users tend to run low.
    if pick(4) == 0:
        initial = pick(_CAP + 1)
    elif rate < 32:
        initial = _CAP - pick(13)
    else:
        initial = pick(13)

    if not days:
        # A recent checkpoint, occasionally spanning a daily allowance.
        count = pick(10)
        if pick(6) == 0:
            cut = pick(count + 1)
            return initial, bytes(cut) + b"\x01" + bytes(count - cut)
        return initial, bytes(count)

    events = bytearray(pick(rate + 1))
    weekday = pick(7)
    for day in range(days):
        events.append(1)
        if (weekday + day) % 7 < 5:
            requests = rate - 6 + pick(13)
        else:
            requests = pick(rate // 4 + 1)
        events.extend(bytes(requests))
    return initial, bytes(events)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    table = (bytes(max(0, s - 1) for s in range(_CAP + 1)),
             bytes(min(_CAP, s + _GRANT) for s in range(_CAP + 1)))
    histories = [_history(pick, 0) for _ in range(32)]
    histories.extend(_history(pick, 7 + pick(29)) for _ in range(16))
    histories.extend(_history(pick, 182 + pick(92)) for _ in range(16))
    for i in range(len(histories) - 1, 0, -1):
        j = pick(i + 1)
        histories[i], histories[j] = histories[j], histories[i]
    return {_LABEL: (table, tuple(histories))}


def _balance(initial, events, cap, grant):
    # The part already processed maps x to clamp(x + shift, low, high).
    low = shift = 0
    high = cap
    end = len(events)
    find = events.rfind
    while end:
        at = find(b"\x01", 0, end)
        # Prepend all consecutive requests following this grant.
        shift -= end - at - 1
        ceiling = cap + shift
        if ceiling <= low:
            return low
        if ceiling < high:
            high = ceiling
        if at < 0:
            break

        # Prepend the grant itself.
        shift += grant
        if shift >= high:
            return high
        if shift > low:
            low = shift
        end = at
    return min(high, max(low, initial + shift))


def special(label, table, histories):
    """Compute the ordered final balances for the two-event printing policy."""
    cap = len(table[0]) - 1
    grant = table[1][0]
    answers = []
    for state, events in histories:
        if len(events) <= 8:
            for event in events:
                state = table[event][state]
        else:
            state = _balance(state, events, cap, grant)
        answers.append(state)
    return tuple(answers)
