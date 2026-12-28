"""Online shelf replenishment priorities after point-of-sale and count feeds."""

from bisect import bisect_left, insort
from heapq import heapify, heappop
from random import Random


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    aisles, width = 30, 120
    n = aisles * width
    levels = (6, 8, 10, 12, 15, 18, 20, 24, 30, 36)
    target = [levels[pick(len(levels))] for _ in range(n)]
    stock = [pick(units + 5) for units in target]
    initial = tuple(target[i] - stock[i] for i in range(n))

    # Open the list before any transactions arrive.
    batches = [()]
    forecast = 15 + pick(6)
    recount = 38 + pick(8)
    for poll in range(1, 56):
        if poll == forecast:
            # A new demand plan adjusts each aisle and individual shelf.
            ids = range(n)
            for aisle in range(aisles):
                shift = pick(7) - 3
                for i in range(aisle * width, (aisle + 1) * width):
                    target[i] = max(1, target[i] + shift + pick(3) - 1)
        elif poll == recount:
            # One section reports fresh counts after a restocking pass.
            start = pick(aisles - 8 + 1) * width
            ids = range(start, start + 8 * width)
            for i in ids:
                if pick(4) == 0:
                    stock[i] = target[i] + pick(4)
                else:
                    stock[i] = max(0, stock[i] + pick(5) - 2)
        else:
            touched = set()
            for _ in range(4 + pick(21)):
                i = pick(n)
                if pick(10) == 0:
                    stock[i] += 6 * (1 + pick(2))
                elif stock[i]:
                    stock[i] = max(0, stock[i] - 1 - pick(3))
                else:
                    continue
                touched.add(i)
            ids = sorted(touched)
        batches.append(tuple((i, target[i] - stock[i]) for i in ids))
    return {"Retail shelf refill list after sales and counts": (initial, 24, tuple(batches))}


class _RefillList:
    __slots__ = "keys", "k", "bits", "limit", "head", "cut", "answer"

    def __init__(self, initial, k):
        n = len(initial)
        bits = (n - 1).bit_length()
        # Lower keys come first. The ID occupies the low bits, breaking ties.
        self.keys = [i - (score << bits) for i, score in enumerate(initial)]
        self.bits = bits
        self.k = k
        self.limit = min(n, k + max(8, k // 2))
        self.answer = None

    def _rebuild(self):
        keys, size = self.keys, self.limit
        if size * 4 < len(keys):
            pool = keys.copy()
            heapify(pool)
            self.head = [heappop(pool) for _ in range(size)]
        else:
            self.head = sorted(keys)[:size]
        if size == len(keys):
            # Keep even the worst legal replacement when tracking every ID.
            self.cut = (10**12 << self.bits) + size - 1
        else:
            self.cut = self.head[-1]

    def _publish(self):
        mask = (1 << self.bits) - 1
        self.answer = tuple(key & mask for key in self.head[:self.k])
        return self.answer

    def apply(self, batch):
        keys, bits = self.keys, self.bits
        if self.answer is None or 5 * len(batch) >= len(keys):
            for i, score in batch:
                keys[i] = i - (score << bits)
            self._rebuild()
            return self._publish()
        if not batch:
            return self.answer

        # The sorted head contains exactly the keys at or below cut.
        head, cut = self.head, self.cut
        edge = head[self.k - 1]
        changed = False
        for i, score in batch:
            old = keys[i]
            new = i - (score << bits)
            if old == new:
                continue
            keys[i] = new
            if old <= cut:
                head.pop(bisect_left(head, old))
                if old <= edge:
                    changed = True
            if new <= cut:
                insort(head, new)
                if new <= edge:
                    changed = True
                if len(head) > self.limit:
                    head.pop()
                    cut = head[-1]
        self.cut = cut
        if len(head) < self.k:
            self._rebuild()
        elif not changed:
            return self.answer
        return self._publish()


def special(initial, k):
    """Create an independent ranking. Each apply returns an ordered ID tuple."""
    return _RefillList(initial, k)
