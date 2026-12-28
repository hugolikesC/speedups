"""Review delivery rounds in descending order of forecast lateness."""

from collections import defaultdict
from random import Random


_NAME = 'Delivery rounds ranked by forecast lateness'


def cases(seed):
    random = Random(seed).random

    def draw(n):
        return int(random() * n)

    depots = 28 + draw(6)
    rounds = 64 + draw(25)
    n = depots * rounds
    capacity = 4 * depots
    margin = [10 + draw(31) for _ in range(n)]
    delays = [draw(31) for _ in range(depots)]

    def forecast(i):
        detour = 5 + draw(21) if draw(20) == 0 else 0
        return delays[i // rounds] + draw(19) - 9 + detour - margin[i]

    initial = tuple(forecast(i) for i in range(n))
    batches = []
    for tick in range(1, 21):
        if tick in (7, 17):
            batches.append(())
            continue
        complete = tick % 4 == 0
        count = depots if complete else depots // 2 + draw(depots // 3 + 1)
        order = list(range(depots))
        batch = []
        for j in range(count):
            m = j + draw(depots - j)
            order[j], order[m] = order[m], order[j]
            depot = order[j]
            # A new regional plan replaces all estimates. Between plans,
            # reporting depots smooth their local departure delays.
            delay = draw(31)
            delays[depot] = delay if complete else (delays[depot] + delay) // 2
            base = depot * rounds
            batch.extend((i, forecast(i)) for i in range(base, base + rounds))
        batches.append(tuple(batch))
    return {_NAME: (initial, capacity, tuple(batches))}


class _Review:
    def __init__(self, initial, k):
        self.scores = list(initial)
        self.k = k
        self.last = None

    def apply(self, batch):
        if not batch and self.last is not None:
            return self.last
        scores = self.scores
        for i, score in batch:
            scores[i] = score

        # ID order within a minute follows from the order of the scan.
        groups = defaultdict(list)
        for i, score in enumerate(scores):
            if score >= 0:
                groups[score].append(i)

        leading = []
        k = self.k
        for minute in sorted(groups, reverse=True):
            leading.extend(groups[minute])
            if len(leading) >= k:
                break
        if len(leading) < k:
            # On a quiet shift, fill remaining places with early rounds.
            groups.clear()
            for i, score in enumerate(scores):
                if score < 0:
                    groups[score].append(i)
            for minute in sorted(groups, reverse=True):
                leading.extend(groups[minute])
                if len(leading) >= k:
                    break
        self.last = tuple(leading[:k])
        return self.last


def special(initial, k):
    return _Review(initial, k)
