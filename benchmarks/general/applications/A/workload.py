"""Keep a dispatch board ordered by projected minutes past the delivery window."""

from bisect import bisect_left, insort
from heapq import heapify, heapreplace
from itertools import islice
from random import Random


def cases(seed):
    draw = Random(seed).random
    routes = []
    disrupted = []
    scores = []
    for _ in range(180):
        stops = 8 + int(9 * draw())
        route = (len(scores), stops)
        routes.append(route)
        delay = int(37 * draw()) - 22
        if draw() < 0.08:
            disrupted.append(route)
            delay += 20 + int(26 * draw())
        scores.extend(delay + int(17 * draw()) - 8 for _ in range(stops))

    initial = tuple(scores)
    batches = [()]  # The first poll displays the current forecasts.
    for _ in range(47):
        if draw() < 0.10:
            batches.append(())
            continue
        pool = disrupted if disrupted and draw() < 0.35 else routes
        start, stops = pool[int(len(pool) * draw())]
        count = 1 + int(4 * draw())
        first = start + int((stops - count + 1) * draw())
        shift = int(21 * draw()) - 10
        if draw() < 0.08:
            shift += 15 + int(26 * draw())
        edits = []
        for delivery in range(first, first + count):
            scores[delivery] += shift + int(5 * draw()) - 2
            edits.append((delivery, scores[delivery]))
        batches.append(tuple(edits))
    return {"Deliveries with the greatest forecast delay": (initial, 12, tuple(batches))}


class _DispatchBoard:
    def __init__(self, initial, k):
        self.scores = list(initial)
        self.k = k
        self.capacity = min(len(initial), 2 * k)
        self._select()

    def _select(self):
        scores = self.scores
        if self.capacity == len(scores):
            self.pool = sorted((-v, i) for i, v in enumerate(scores))
            self.cut = (10**12, len(scores))  # Admit the entire legal score range.
        else:
            # Keep the worst candidate at the root, with larger ID losing ties.
            entries = enumerate(scores)
            heap = [(v, -i) for i, v in islice(entries, self.capacity)]
            heapify(heap)
            minimum = heap[0][0]
            for i, value in entries:
                # On a tie this ID is later than every ID already considered.
                if value > minimum:
                    heapreplace(heap, (value, -i))
                    minimum = heap[0][0]
            self.pool = sorted((-v, -neg_id) for v, neg_id in heap)
            self.cut = self.pool[-1]
        self.reply = tuple(i for _, i in self.pool[:self.k])

    def apply(self, batch):
        if not batch:
            return self.reply
        scores = self.scores
        # Avoid quadratic insertion work among many simultaneous arrivals.
        if len(batch) * len(batch) > len(scores):
            for i, value in batch:
                scores[i] = value
            self._select()
            return self.reply

        pool, cut = self.pool, self.cut
        threshold = -cut[0]
        visible = pool[self.k - 1]
        dirty = False
        for i, value in batch:
            old = scores[i]
            if old == value:
                continue
            scores[i] = value
            if old < threshold and value < threshold:
                continue
            before = (-old, i)
            after = (-value, i)
            if before <= cut:
                pool.pop(bisect_left(pool, before))
            if after <= cut:
                insort(pool, after)
            if before <= visible or after <= visible:
                dirty = True

        # The pool contains exactly the keys at or ahead of the stored cutoff.
        if len(pool) < self.k:
            self._select()
        else:
            if len(pool) > self.capacity:
                del pool[self.capacity:]
                self.cut = pool[-1]
            if dirty:
                self.reply = tuple(i for _, i in pool[:self.k])
        return self.reply


def special(initial, k):
    return _DispatchBoard(initial, k)
