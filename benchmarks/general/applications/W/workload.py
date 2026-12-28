"""Rank delivery stops by projected minutes past the receiving deadline."""

from heapq import nlargest
from random import Random


def cases(seed):
    rng = Random(seed)

    def pick(n):
        return int(rng.random() * n)

    routes, stops = 128, 28
    # Stops on one route share a forecast delay but have different margins
    # between their scheduled arrivals and receiving deadlines.
    delay = [pick(41) - 5 for _ in range(routes)]
    margin = [5 + pick(30) for _ in range(routes * stops)]
    scores = [delay[i // stops] - spare + pick(7) - 3
              for i, spare in enumerate(margin)]
    initial = tuple(scores)
    batches = [()]  # Opening view before any new reports arrive.
    for minute in range(1, 56):
        if minute % 15 == 0:
            # A new network forecast covers the whole fixed manifest.
            for r in range(routes):
                delay[r] += pick(17) - 8
            for i, spare in enumerate(margin):
                scores[i] = delay[i // stops] - spare + pick(7) - 3
            batches.append(tuple(enumerate(scores)))
        elif pick(6) == 0:
            batches.append(())
        else:
            # A local adjustment affects a short run of upcoming stops.
            route = pick(routes)
            length = 1 + pick(8)
            start = route * stops + pick(stops - length + 1)
            change = 12 + pick(20) if pick(12) == 0 else pick(13) - 6
            edits = []
            for i in range(start, start + length):
                scores[i] += change
                edits.append((i, scores[i]))
            batches.append(tuple(edits))
    return {'Delivery stops at risk of missing receiving deadlines':
            (initial, 24, tuple(batches))}


class _Board:
    """Keep a reserve of runners-up above a fixed score and ID boundary."""

    __slots__ = ('scores', 'k', 'keep', 'pool', 'floor', 'edge', 'answer')

    def __init__(self, initial, k):
        self.scores = list(initial)
        self.k = k
        self.keep = min(len(initial), 2 * k)
        self.answer = None

    def _select(self, ids):
        # The caller supplies IDs in ascending order. Both choices preserve
        # that order for tied scores.
        score = self.scores.__getitem__
        if 4 * self.keep < len(ids):
            best = nlargest(self.keep, ids, key=score)
        else:
            best = sorted(ids, key=score, reverse=True)[:self.keep]
        self.pool = set(best)
        self.edge = best[-1]
        self.floor = self.scores[self.edge]
        self.answer = tuple(best[:self.k])
        return self.answer

    def apply(self, batch):
        scores = self.scores
        if self.answer is None:
            for i, value in batch:
                scores[i] = value
            return self._select(range(len(scores)))
        if not batch:
            return self.answer

        floor, edge = self.floor, self.edge
        cutoff = scores[self.answer[-1]]
        pool = self.pool
        refresh = False
        for i, value in batch:
            old = scores[i]
            scores[i] = value
            if old < floor and value < floor:
                continue
            if old == value:
                continue
            if value > floor or (value == floor and i <= edge):
                pool.add(i)
            else:
                pool.discard(i)
            if old >= cutoff or value >= cutoff:
                refresh = True

        # Every retained ID outranks every excluded one. The boundary can
        # outlive the stop that established it.
        if len(pool) < self.k:
            return self._select(range(len(scores)))
        if len(pool) > 2 * self.keep:
            return self._select(sorted(pool))
        if refresh:
            best = sorted(pool)
            best.sort(key=scores.__getitem__, reverse=True)
            self.answer = tuple(best[:self.k])
        return self.answer


def special(initial, k):
    return _Board(initial, k)
