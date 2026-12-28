"""Plan roll changes for an ordered batch of vinyl signs."""

from bisect import bisect_right
from itertools import accumulate
from random import Random


def label():
    return ("Compare vinyl stock and threading options for a sign order",
            "Check measured stock lots for a short rush order")


def cases(seed):
    random = Random(seed).random

    def pick(n):
        return int(random() * n)

    # Keep copies of each design together in installation order.
    panels = []
    for _ in range(12 + pick(3)):
        length = 45 + pick(216)
        panels.extend([length] * (3 + pick(4)))

    # Review a roll size and a feed setup, then compare another roll and
    # feed method. Nominal stock sizes and threading allowances are in cm.
    sizes = ((900, 1000, 1200), (1500, 1800, 2000), (2400, 2500, 3000))
    setup = (1, 1000, 1500, 2500, 1, 35, 80)
    changes = []
    for _ in range(8 + pick(3)):
        stock = pick(3)
        feed = 1 + pick(2)
        allowance = (25 if feed == 1 else 70) + 5 * pick(6)
        other = (stock + 1 + pick(2)) % 3
        changes.extend(((0, stock), (1 + stock, sizes[stock][pick(3)]),
                        (4, feed), (4 + feed, allowance),
                        (0, other), (4, 0 if pick(3) == 0 else 3 - feed)))
    ordinary = ("lines", tuple(panels), setup, tuple(changes))

    # Survey batches of short rolls. Enter the guaranteed length and the
    # measured feed loss separately, observing the plan after each edit.
    rush = tuple(50 + pick(161) for _ in range(9 + pick(6)))
    survey = []
    for _ in range(24 + pick(6)):
        survey.extend(((1, 420 + pick(561)), (5, 20 + pick(61))))
    adverse = ("lines", rush, (0, 600, 1500, 2500, 1, 35, 80), tuple(survey))
    return {"ordinary": ordinary, "adverse": adverse}


def _ends(positions, length, loss):
    # A prefix difference includes one extra gap beyond the final panel.
    last = len(positions) - 1
    if not last:
        return (0,)
    # The interface tests the first piece with a gap even on an empty roll.
    stop = bisect_right(positions, length + 1) - 1 if positions[1] <= length else 0
    ends = []
    capacity = length - loss + 1
    while stop < last:
        ends.append(stop)
        # The first panel on each replacement roll is already committed.
        stop = bisect_right(positions, positions[stop] + capacity, stop + 2) - 1
    ends.append(last)
    return tuple(ends)


def special(payload):
    """Return each plan as exclusive panel ends, then the final settings."""
    operation, panels, initial, edits = payload
    if operation != "lines":
        raise ValueError(operation)
    positions = tuple(accumulate((x + 1 for x in panels), initial=0))
    state = list(initial)
    plans = {}
    replies = []
    for field, value in edits:
        state[field] = value
        mode = state[4]
        key = state[1 + state[0]], state[4 + mode] if mode else 0
        plan = plans.get(key)
        if plan is None:
            plan = _ends(positions, *key)
            plans[key] = plan
        replies.append(plan)
    return tuple(replies), tuple(state)
