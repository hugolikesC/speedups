"""Rank a fixed dispatch manifest by predicted minutes past the promise."""

from collections import Counter
from random import Random


def cases(seed):
    random = Random(seed).random

    def pick(n):
        return int(random() * n)

    routes = 44 + pick(9)
    stops = 62 + pick(16)
    k = 18 + 6 * pick(3)
    scores = []
    for _ in range(routes):
        delay = pick(21) + pick(21) - 10
        drift = pick(25) - 12
        for stop in range(stops):
            slack = 10 + pick(51)
            scores.append(delay + drift * stop // stops - slack)
    initial = tuple(scores)
    batches = []

    def spot_checks(count):
        for _ in range(count):
            size = 1 + pick(12)
            revised = set()
            batch = []
            while len(batch) < size:
                i = pick(len(scores))
                if i not in revised:
                    revised.add(i)
                    scores[i] += pick(11) - 5
                    batch.append((i, scores[i]))
            batches.append(tuple(batch))

    def reforecast(first, count, shift):
        batch = []
        for route in range(first, first + count):
            delay = shift + pick(7) - 3
            for i in range(route * stops, (route + 1) * stops):
                scores[i] += delay + pick(5) - 2
                batch.append((i, scores[i]))
        batches.append(tuple(batch))

    def local_changes(count, smallest, largest, low, high):
        for _ in range(count):
            width = smallest + pick(largest - smallest + 1)
            first = pick(routes - width + 1)
            reforecast(first, width, low + pick(high - low + 1))

    # Individual corrections, departures, a traffic disruption and recovery.
    spot_checks(6)
    batches.append(())
    local_changes(8, 1, 3, -4, 8)
    spot_checks(7)
    reforecast(0, routes, pick(5) - 2)
    local_changes(4, 4, 10, 3, 10)
    batches.append(())
    spot_checks(6)
    local_changes(5, 2, 6, -6, 2)
    reforecast(0, routes, pick(5) - 2)
    spot_checks(7)
    batches.append(())
    return {"Delivery dispatch by predicted lateness": (initial, k, tuple(batches))}


class _Board:
    __slots__ = ("scores", "k", "answer", "floor", "pool")

    def __init__(self, initial, k):
        self.scores = list(initial)
        self.k = k
        self.answer = ()

    def _refill(self):
        # Minute scores often tie. Include the complete boundary minute.
        counts = Counter(self.scores)
        left = 3 * self.k
        for minute in sorted(counts, reverse=True):
            left -= counts[minute]
            if left <= 0:
                break
        self.floor = minute
        self.pool = {i for i, value in enumerate(self.scores) if value >= minute}

    def apply(self, batch):
        scores, k, answer = self.scores, self.k, self.answer
        if answer and not batch:
            return answer

        if not answer or 3 * k >= len(scores):
            for i, value in batch:
                scores[i] = value
            if 3 * k >= len(scores):
                order = sorted(range(len(scores)), key=scores.__getitem__, reverse=True)
                self.answer = tuple(order[:k])
                return self.answer
            self._refill()
        else:
            floor, pool = self.floor, self.pool
            edge = scores[answer[-1]]
            dirty = False
            for i, value in batch:
                old = scores[i]
                if old == value:
                    continue
                scores[i] = value
                if old < floor:
                    if value < floor:
                        continue
                    pool.add(i)
                elif value < floor:
                    pool.remove(i)
                if old >= edge or value >= edge:
                    dirty = True
            if not dirty:
                return answer
            if len(pool) < k:
                self._refill()

        # Stable descending sort retains ascending ID order on tied minutes.
        order = sorted(self.pool)
        order.sort(key=scores.__getitem__, reverse=True)
        if len(order) > 6 * k:
            minute = scores[order[3 * k - 1]]
            if minute > self.floor:
                self.floor = minute
                self.pool = {i for i in order if scores[i] >= minute}
        self.answer = tuple(order[:k])
        return self.answer


def special(initial, k):
    return _Board(initial, k)
