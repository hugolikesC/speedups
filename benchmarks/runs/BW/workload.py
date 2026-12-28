"""Finite queue with batched arrivals, service and idle periods."""

from random import Random


def _queue(capacity, events):
    nexts = []
    costs = []
    for q in range(capacity + 1):
        targets = []
        charges = []
        for arrivals, service in events:
            balance = q + arrivals - service
            pending = min(capacity, max(0, balance))
            dropped = max(0, balance - capacity)
            unused = max(0, -balance)
            targets.append(pending)
            charges.append(pending + 31 * dropped + 2 * unused)
        nexts.append(tuple(targets))
        costs.append(tuple(charges))
    return tuple(nexts), tuple(costs)


def cases(seed):
    draw = Random(seed).random

    def pick(size):
        return int(draw() * size)

    capacity = 60 + pick(32)
    events = (
        (0, 0),                         # idle
        (1, 0), (3, 1), (5, 2),         # rising backlog
        (6 + pick(8), 0),               # burst
        (0, 1), (1, 3), (2, 5),         # falling backlog
        (0, 5 + pick(8)),               # extra service
    )
    requests = []
    for i in range(72 + pick(16)):
        start = (0, capacity)[i] if i < 2 else pick(capacity + 1)
        runs = [(4, 0)] if i == 0 else []
        for _ in range(4 + pick(4)):
            phases = [
                (1 + pick(3), 1 + pick(32)),
                (4, pick(16)),
                (5 + pick(3), 1 + pick(32)),
                (8, pick(16)),
                (0, 1 + pick(64)),
            ]
            # One sustained phase per cycle, including possible long pauses.
            j = pick(5)
            symbol, count = phases[j]
            phases[j] = (symbol, count + 384 + pick(1024))
            runs.extend(phases)
        requests.append((start, tuple(runs)))
    return {"queue-backlog": (_queue(capacity, events), requests)}


def special(spec):
    """Compile each event's time to saturation and transient charge."""
    nexts, costs = spec
    capacity = len(nexts) - 1
    columns = []
    for b, low in enumerate(nexts[0]):
        step = low + nexts[capacity][b] - capacity
        if step == 0:
            columns.append([(0, q, costs[q][b], 0, 0) for q in range(capacity + 1)])
            continue

        end = capacity if step > 0 else 0
        rate = costs[end][b]
        column = [None] * (capacity + 1)
        column[end] = (0, end, rate, 0, step)
        # Moving away from the fixed point visits every successor first.
        order = range(capacity - 1, -1, -1) if step > 0 else range(1, capacity + 1)
        for q in order:
            ticks, _, _, offset, _ = column[nexts[q][b]]
            column[q] = (ticks + 1, end, rate, offset + costs[q][b] - rate, step)
        columns.append(column)
    return _Queue(columns)


class _Queue:
    __slots__ = ("columns",)

    def __init__(self, columns):
        self.columns = columns

    def apply(self, request):
        q, runs = request
        total = 0
        columns = self.columns
        for b, n in runs:
            ticks, end, rate, offset, step = columns[b][q]
            if n >= ticks:
                total += n * rate + offset
                q = end
            else:
                # Before saturation each charge is just the new backlog.
                last = q + n * step
                total += n * (q + step + last) // 2
                q = last
        return q, total
