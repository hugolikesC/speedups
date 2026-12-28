"""A device with a sustained energy allowance and a limited burst budget."""

from random import Random


def _device(capacity, allowance):
    a = allowance
    demand = (1, a // 2, a - 1, a, a + 1, a + 3, 2 * a + 1)
    nexts, costs = [], []
    for credit in range(capacity + 1):
        available = credit + a
        draw = tuple(min(available, wanted) for wanted in demand)
        left = tuple(min(capacity, available - used) for used in draw)
        # The last symbol restarts the governor with full burst credit.
        nexts.append(left + (capacity,))
        costs.append(draw + (a,))
    return tuple(nexts), tuple(costs)


def cases(seed):
    rng = Random(seed)

    def pick(bound):
        return int(rng.random() * bound)

    capacity = 60 + pick(33)
    spec = _device(capacity, 5 + pick(6))
    reset = len(spec[0][0]) - 1
    requests = []
    for i in range(72 + pick(21)):
        start = (0, capacity)[i] if i < 2 else pick(capacity + 1)
        runs = [(reset, 0)] if i == 0 else []
        for j in range(8 + pick(9)):
            runs.append((pick(reset), 220 + pick(401)))
            if (i == 0 and j == 0) or pick(16) == 0:
                runs.append((reset, 1))
            elif pick(3) == 0:
                runs.append((pick(reset), 1 + pick(24)))
        requests.append((start, tuple(runs)))
    return {"device-power-budget": (spec, requests)}


class _Governor:
    __slots__ = ("_capacity", "_modes")

    def __init__(self, spec):
        nexts, costs = spec
        capacity = len(nexts) - 1
        self._capacity = capacity
        # For a clipped shift, one endpoint stays put. The other gives
        # the signed displacement. Reset is equivalent to shifting by C.
        self._modes = tuple(
            (low + high - capacity, base)
            for low, high, base in zip(nexts[0], nexts[-1], costs[0])
        )

    def apply(self, request):
        credit, runs = request
        capacity, modes = self._capacity, self._modes
        total = 0
        for symbol, ticks in runs:
            shift, base = modes[symbol]
            total += ticks * base
            if ticks >= capacity:
                # Any nonzero integer shift has reached its endpoint.
                if shift < 0:
                    total += credit
                    credit = 0
                elif shift > 0:
                    credit = capacity
            elif shift < 0:
                spent = -shift * ticks
                if spent > credit:
                    spent = credit
                credit -= spent
                total += spent
            else:
                credit += shift * ticks
                if credit > capacity:
                    credit = capacity
        return credit, total


def special(spec):
    return _Governor(spec)
