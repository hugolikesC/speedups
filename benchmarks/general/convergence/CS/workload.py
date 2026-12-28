"""Remaining shared print allowances after independent copier histories."""

from random import Random


MONO, COLOR, MONTH, YEAR = 0, 1, 2, 3
ALLOWANCE = 120
CARRY = 40


def _table():
    states = range(ALLOWANCE + CARRY + 1)
    return (
        bytes(max(0, s - 1) for s in states),
        bytes(max(0, s - 4) for s in states),
        bytes(ALLOWANCE + min(CARRY, s) for s in states),
        bytes([ALLOWANCE]) * len(states),
    )


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    histories = []
    for _ in range(64):
        month = pick(12)
        initial = ALLOWANCE if month == 0 else ALLOWANCE + pick(CARRY + 1)
        usual = 64 + pick(51)
        color_percent = 3 + pick(17)
        complete = 8 + pick(7)
        events = bytearray()
        for period in range(complete + 1):
            pages = usual + pick(25)
            if period == complete:
                pages = pick(pages + 1)
            while pages:
                job = min(pages, 1 + pick(6))
                code = COLOR if pick(100) < color_percent else MONO
                events.extend(bytes([code]) * job)
                pages -= job
            if period < complete:
                month = (month + 1) % 12
                events.append(MONTH if month else YEAR)
        histories.append((initial, bytes(events)))
    return {"Shared copier credits with monthly carryover": (_table(), tuple(histories))}


def special(label, table, histories):
    """Combine page charges within each period and carry limits across periods."""
    ceiling = len(table[MONO]) - 1
    grant = table[MONTH][0]
    carry = ceiling - grant
    premium = table[MONO][-1] - table[COLOR][-1]
    renewal = table[YEAR][0]
    answers = []
    for initial, events in histories:
        begin = events.rfind(YEAR) + 1
        end = len(events)
        # The processed suffix takes x to min(high, max(low, x + shift)).
        low, high, shift = 0, ceiling, 0
        while True:
            boundary = events.rfind(MONTH, begin, end)
            if boundary < 0:
                balance = renewal if begin else initial
                cost = end - begin + premium * events.count(COLOR, begin, end)
                balance = max(0, balance - cost)
                answers.append(min(high, max(low, balance + shift)))
                break

            start = boundary + 1
            cost = end - start + premium * events.count(COLOR, start, end)
            shift += grant - cost
            # Only 0..carry credits can enter this month from an earlier one.
            if shift >= high:
                answers.append(high)
                break
            if shift + carry <= low:
                answers.append(low)
                break
            if shift > low:
                low = shift
            if shift + carry < high:
                high = shift + carry
            end = boundary
    return tuple(answers)
