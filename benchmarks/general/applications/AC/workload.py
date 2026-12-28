"""Daily OCR correction queue for an archive of scanned product manuals."""

from bisect import bisect_left, bisect_right, insort
from heapq import heapify, heappop
from random import Random


def cases(seed):
    rand = Random(seed).random

    def pick(limit):
        return int(rand() * limit)

    n = 4000
    pages = tuple(8 + pick(65) if pick(5) else 80 + pick(400) for _ in range(n))
    # Older scans tend to have a larger fraction of unreadable pages.
    scales = tuple(20 if pick(8) else 3 for _ in range(n))

    def audit():
        return [pick(p // scale + 1) for p, scale in zip(pages, scales)]

    # Sampling a page gives longer manuals more opportunities for a report.
    ends = []
    total = 0
    for p in pages:
        total += p
        ends.append(total)

    scores = audit()
    initial = tuple(scores)
    batches = []
    for day in range(56):
        if day in (18, 39):
            scores = audit()
            batch = tuple(enumerate(scores))
        elif day % 7 >= 5:
            batch = ()
        else:
            changes = []
            seen = set()
            target = 3 + pick(16)
            while len(changes) < target:
                i = bisect_right(ends, pick(total))
                if i in seen:
                    continue
                seen.add(i)
                old = scores[i]
                if old and (old == pages[i] or pick(3)):
                    new = old - 1 - pick(min(12, old))
                else:
                    new = old + 1 + pick(min(8, pages[i] - old))
                scores[i] = new
                changes.append((i, new))
            batch = tuple(changes)
        batches.append(batch)
    return {"Scanned manual OCR correction queue": (initial, 25, tuple(batches))}


class _Queue:
    def __init__(self, initial, k):
        self.k = k
        self.capacity = min(2 * k, len(initial))
        self.bits = (len(initial) - 1).bit_length()
        self.mask = (1 << self.bits) - 1
        # A smaller key is better. Low bits retain the ID even for negative keys.
        self.keys = [i - (score << self.bits) for i, score in enumerate(initial)]
        self.answer = None

    def _rebuild(self):
        pool = self.keys.copy()
        size = self.capacity
        if 4 * size < len(pool):
            heapify(pool)
            self.head = [heappop(pool) for _ in range(size)]
        else:
            pool.sort()
            self.head = pool if size == len(pool) else pool[:size]
        # If all IDs fit, even the lowest legal score can stay in the list.
        if size == len(self.keys):
            self.limit = (10**12 + 1) << self.bits
        else:
            self.limit = self.head[-1]

    def apply(self, batch):
        if not batch and self.answer is not None:
            return self.answer

        keys, bits = self.keys, self.bits
        if self.answer is None or 4 * len(batch) >= len(keys):
            for i, score in batch:
                keys[i] = i - (score << bits)
            self._rebuild()
        else:
            # The fixed limit certifies that every omitted key is worse.
            head, limit = self.head, self.limit
            kth = head[self.k - 1]
            touched = False
            for i, score in batch:
                old, new = keys[i], i - (score << bits)
                if old == new:
                    continue
                keys[i] = new
                if old > limit and new > limit:
                    continue
                if old <= limit:
                    del head[bisect_left(head, old)]
                if new <= limit:
                    insort(head, new)
                if old <= kth or new <= kth:
                    touched = True

            if len(head) < self.k:
                self._rebuild()
            elif len(head) > self.capacity:
                del head[self.capacity:]
                self.limit = head[-1]
            if not touched:
                return self.answer

        mask = self.mask
        self.answer = tuple(key & mask for key in self.head[:self.k])
        return self.answer


def special(initial, k):
    return _Queue(initial, k)
