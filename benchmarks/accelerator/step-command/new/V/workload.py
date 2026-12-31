"""Project copy sets, paper consumption and billing for a drawing register."""

from itertools import cycle, islice


def generate(seed, ticks):
    # Read fixed groups of bits as choices from the shop's price and job lists.
    choices = (seed + 1) * 3_271_925_309

    def pick(bits):
        nonlocal choices
        value = choices & ((1 << bits) - 1)
        choices >>= bits
        return value

    notices = 14 + pick(4)
    plans = 3 + pick(3)
    notice_price = 4 + pick(2)
    plan_price = 15 + pick(3)
    assembly = 40 + 5 * pick(2)
    # The customer has already paid for a single proof set.
    state = (
        notices, plans, notices + plans,
        notices * notice_price + plans * plan_price + assembly,
    )

    def meeting(minimum_sets):
        copies = minimum_sets + pick(3)
        new_notices = 1 + pick(2)
        new_plans = pick(2)
        return (
            (1, 0, 0, 0, new_notices),
            (0, 1, 0, 0, new_plans),
            (copies, copies, 1, 0, 0),
            (copies * notice_price, copies * plan_price, 0, 1, copies * assembly),
        )

    schedule = (meeting(4), meeting(10), meeting(16))
    return state, schedule, ticks


def direct(state, schedule, ticks):
    notices, plans, sheets, cents = state
    for step in islice(cycle(schedule), ticks):
        copies = step[2][0]
        charges = step[3]
        sheets += copies * (notices + plans)
        cents += charges[0] * notices + charges[1] * plans + charges[4]
        notices += step[0][4]
        plans += step[1][4]
    return notices, plans, sheets, cents
