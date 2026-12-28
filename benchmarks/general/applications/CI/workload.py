"""A factory dispatch board ranked by forecast minutes past the due time."""

from bisect import bisect_left, insort
from heapq import heapify, heappop
from random import Random


def cases(seed):
    rng = Random(seed)

    def draw(stop):
        return int(rng.random() * stop)

    # The planning system reports estimates in five-minute increments.
    delay = [5 * draw(17) for _ in range(48)]
    queues = [[] for _ in delay]
    forecasts = []
    for order in range(3072):
        cell = draw(len(queues))
        queues[cell].append(order)
        allowance = 5 * draw(49)
        forecasts.append(delay[cell] - allowance)

    initial = tuple(forecasts)
    batches = []
    for poll in range(40):
        if poll % 10 == 0:
            batches.append(())
            continue
        # Most polls collect a few cell reports. Shift reviews cover more cells.
        count = 6 + draw(5) if poll % 10 == 9 else 1 + draw(3)
        remaining = list(range(len(queues)))
        edits = []
        for _ in range(count):
            cell = remaining.pop(draw(len(remaining)))
            shift = (-10, -5, -5, 5, 5, 10)[draw(6)]
            for order in queues[cell]:
                correction = 5 * (draw(5) - 2) if draw(5) == 0 else 0
                forecasts[order] += shift + correction
                edits.append((order, forecasts[order]))
        batches.append(tuple(edits))

    return {"Factory work orders by forecast lateness": (initial, 40, tuple(batches))}


class _Board:
    """Keep a sorted reserve behind the visible rows of the dispatch board."""

    def __init__(self, initial, k):
        n = len(initial)
        self.n = n
        self.k = k
        self.capacity = min(n, k + max(16, k))
        # The lower key wins. The remainder recovers the ID even for negative keys.
        self.keys = [i - n * score for i, score in enumerate(initial)]
        self._refill()

    def _refill(self):
        size = self.capacity
        if size * 4 < self.n:
            heap = self.keys.copy()
            heapify(heap)
            front = [heappop(heap) for _ in range(size)]
        else:
            front = sorted(self.keys)[:size]
        self.front = front
        self.limit = front[-1] if size < self.n else self.n * (10**12 + 1) - 1
        self.answer = tuple(key % self.n for key in front[:self.k])

    def apply(self, batch):
        if not batch:
            return self.answer
        n = self.n
        keys = self.keys
        if 3 * len(batch) >= n:
            # Broad replanning can otherwise shift the same list many times.
            for i, score in batch:
                keys[i] = i - n * score
            self._refill()
            return self.answer

        front = self.front
        limit = self.limit
        capacity = self.capacity
        last_visible = front[self.k - 1]
        changed = False
        for i, score in batch:
            old = keys[i]
            new = i - n * score
            if new == old:
                continue
            keys[i] = new
            if old > limit and new > limit:
                continue
            if old <= limit:
                front.pop(bisect_left(front, old))
            if new <= limit:
                insort(front, new)
                if len(front) > 2 * capacity:
                    del front[capacity:]
                    limit = front[-1]
            if old <= last_visible or new <= last_visible:
                changed = True

        # Never expose a partial batch. Untouched outsiders remain above limit.
        if len(front) < self.k:
            self._refill()
        else:
            self.limit = limit
            if changed:
                self.answer = tuple(key % n for key in front[:self.k])
        return self.answer


def special(initial, k):
    return _Board(initial, k)
