"""Score runs of arcade events with a capped streak multiplier."""

import random


_CAP = 7
_SHORT = (1, 1, 1, 2, 2, 3, 4)


def _rules(bonus):
    nexts = []
    costs = []
    for s in range(_CAP + 1):
        x = s + 1
        up = min(_CAP, s + 1)
        nexts.append((0, max(0, s - 1), up, up, min(_CAP, s + 2)))
        costs.append((-10 - 5 * s, 2 * x, 10 * x, 20 * x, bonus * x))
    return tuple(nexts), tuple(costs)


def cases(seed):
    rng = random.Random(seed)

    def draw(n):
        return int(rng.random() * n)

    spec = _rules(30 + 5 * draw(5))
    requests = []
    for game in range(90):
        start = (_CAP, 0)[game] if game < 2 else draw(_CAP + 1)
        runs = [(0, 0)] if game == 0 else []
        previous = None
        for _ in range(3):
            # One sustained scoring burst per round among many short runs.
            width = 19 + draw(3)
            burst = draw(width)
            for i in range(width):
                if i == burst:
                    choices = (2, 3, 4)
                    count = 400 + draw(241)
                else:
                    choices = (0, 1, 2, 3, 4)
                    count = _SHORT[draw(len(_SHORT))]
                available = [b for b in choices if b != previous]
                previous = available[draw(len(available))]
                runs.append((previous, count))
        requests.append((start, tuple(runs)))
    return {"arcade-streaks": (spec, requests)}


class _Streaks:
    __slots__ = ("table", "rate")

    def __init__(self, spec):
        nexts, costs = spec
        identity = tuple((s, 0) for s in range(_CAP + 1))
        tables = []
        rates = []
        for b in range(len(nexts[0])):
            rows = [identity]
            for _ in range(_CAP):
                rows.append(tuple(
                    (nexts[s][b], points + costs[s][b])
                    for s, points in rows[-1]
                ))
            # After seven identical events all starts share one fixed state.
            fixed = rows[-1][0][0]
            rates.append(costs[fixed][b])
            tables.append(tuple(rows))
        self.table = tuple(tables)
        self.rate = tuple(rates)

    def apply(self, request):
        state, runs = request
        table, rate, cap = self.table, self.rate, _CAP
        total = 0
        for b, count in runs:
            if count > cap:
                total += (count - cap) * rate[b]
                count = cap
            state, points = table[b][count][state]
            total += points
        return state, total


def special(spec):
    """Build an independent scorer for the arcade rules returned by cases."""
    return _Streaks(spec)
