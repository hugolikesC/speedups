"""End-of-shift occupancy of bounded customer service dispatch trays."""

from itertools import islice
from random import Random


_CAPACITY = 16
_STEPS = (1, -1, 2, -3)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    table = tuple(bytes(min(_CAPACITY, max(0, n + change)) for n in range(_CAPACITY + 1))
                  for change in _STEPS)
    histories = []
    for _ in range(48):
        initial = pick(_CAPACITY + 1)
        opening = 8 + pick(3)
        bias = pick(7) - 3
        log = bytearray()
        for hour in range(opening, opening + 8 + pick(4)):
            # Incoming work tends to rise in the morning and after lunch.
            if 9 <= hour < 11 or 13 <= hour < 15:
                intake = 58
            elif 11 <= hour < 13 or hour >= 17:
                intake = 46
            else:
                intake = 51
            share = intake + bias + pick(9) - 4
            for _ in range(90 + pick(71)):
                if pick(100) < share:
                    log.append(2 if pick(10) == 0 else 0)
                else:
                    log.append(3 if pick(14) == 0 else 1)
        histories.append((initial, bytes(log)))
    return {"Customer service dispatch tray occupancy": (table, tuple(histories))}


def special(label, table, histories):
    """Evaluate clipped additions using the exact range of a trailing segment."""
    cap = len(table[0]) - 1
    middle = cap // 2
    # A transition from the middle has room for every allowed step.
    steps = tuple(transition[middle] - middle for transition in table)
    budget = cap * cap
    answers = []
    for state, events in histories:
        if len(events) <= cap:
            for event in events:
                state = table[event][state]
            answers.append(state)
            continue

        # The current suffix maps x to x + net clipped to [peak, cap + low].
        net = peak = low = 0
        for event in islice(reversed(events), budget):
            net += steps[event]
            if net > peak:
                if net - low >= cap:
                    answers.append(cap + low)
                    break
                peak = net
            elif net < low:
                if peak - net >= cap:
                    answers.append(peak)
                    break
                low = net
        else:
            # No proof of independence. Run any untouched prefix normally.
            if len(events) > budget:
                for event in islice(events, len(events) - budget):
                    state = table[event][state]
            answers.append(max(peak, min(cap + low, state + net)))
    return tuple(answers)
