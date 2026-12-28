"""An ordered shortlist of building finish-work requests after each desk poll."""
from bisect import bisect_left
from random import Random


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    # Thirty-two buildings, each with 64 standing work-order positions.
    ages, scores, urgent, regular = [], [], [], []
    for i in range(32 * 64):
        age = pick(30)
        x = pick(100)
        band = int(x >= 55) + int(x >= 85) + int(x >= 97)
        ages.append(age)
        scores.append(1 + 30 * band + age)
        (urgent if band == 3 else regular).append(i)

    # Open at the start of the shift, then refresh every ten minutes.
    batches = [()]
    for _ in range(47):
        updates = []
        for _ in range((0, 1, 1, 1, 2, 2, 3, 4)[pick(8)]):
            if urgent and (not regular or pick(3) == 0):
                # Close an urgent order when its room is ready.
                i = urgent.pop(pick(len(urgent)))
                updates.append((i, 0))
            else:
                # A revised room booking can bring a handover forward.
                i = regular.pop(pick(len(regular)))
                band = 3 if pick(2) else pick(3)
                updates.append((i, 1 + 30 * band + ages[i]))
        # The desk reports only one final decision per item in each poll.
        for i, score in updates:
            if score:
                (urgent if score > 90 else regular).append(i)
        batches.append(tuple(updates))
    return {"Building maintenance handover shortlist": (tuple(scores), 12, tuple(batches))}


def _prefix(scores, count):
    """Collect the best count entries including ID tie breaks."""
    if type(scores) is bytearray and count < len(scores):
        result = []
        find = scores.find
        for level in range(max(scores), -1, -1):
            i = find(level)
            while i >= 0:
                result.append((-level, i))
                if len(result) == count:
                    return result
                i = find(level, i + 1)
    order = sorted(range(len(scores)), key=scores.__getitem__, reverse=True)
    return [(-scores[i], i) for i in order[:count]]


class _Shortlist:
    __slots__ = ("scores", "k", "pool", "reply")

    def __init__(self, initial, k):
        try:
            self.scores = bytearray(initial)
        except (ValueError, OverflowError):
            self.scores = list(initial)
        self.k = k
        self.pool = []
        self.reply = ()

    def apply(self, batch):
        pool = self.pool
        if pool and not batch:
            return self.reply
        scores = self.scores
        k = self.k
        rebuild = not pool or 4 * len(batch) >= len(scores)
        if not rebuild:
            # Freeze the admission boundary until the whole batch is done.
            boundary = pool[-1] if len(pool) < len(scores) else (10**12, len(scores))
            floor = -boundary[0]
        dirty = False
        for i, new in batch:
            old = scores[i]
            if old == new:
                continue
            try:
                scores[i] = new
            except (ValueError, OverflowError):
                scores = self.scores = list(scores)
                scores[i] = new
            if rebuild or (old < floor and new < floor):
                continue
            key = (-old, i)
            if key <= boundary:
                p = bisect_left(pool, key)
                pool.pop(p)
                if p < k:
                    dirty = True
            key = (-new, i)
            if key <= boundary:
                p = bisect_left(pool, key)
                pool.insert(p, key)
                if p < k:
                    dirty = True

        if rebuild or len(pool) < k:
            pool = self.pool = _prefix(scores, min(2 * k, len(scores)))
            dirty = True
        elif len(pool) > 2 * k:
            del pool[2 * k:]
        if dirty:
            self.reply = tuple(i for _, i in pool[:k])
        return self.reply


def special(initial, k):
    """Start an independent, online top-k view of the given scores."""
    return _Shortlist(initial, k)
