"""Rank grocery picking shelves by the units missing from their target fill."""

from random import Random


def cases(seed):
    rng = Random(seed)

    def pick(n):
        return int(rng.random() * n)

    n = 2048 + pick(769)
    k = 48 + pick(49)
    capacity = [6 * (1 + pick(8)) for _ in range(n)]
    gaps = [min(pick(size + 1), pick(size + 1)) for size in capacity]
    initial = tuple(gaps)
    batches = []
    for wave in range(1, 21):
        full = wave % 4 == 0
        demand = 50 + pick(31)
        updates = []
        for item, size in enumerate(capacity):
            old = gaps[item]
            gap = old
            # A stockroom delivery can refill one or more cases before picking.
            if gap and pick(10) < (4 if 2 * gap >= size else 1):
                cases_in = 1 + pick((gap + 5) // 6)
                gap = max(0, gap - 6 * cases_in)
            if pick(100) < demand:
                gap = min(size, gap + 1 + pick(5))
            if full or gap != old:
                updates.append((item, gap))
                gaps[item] = gap
        batches.append(tuple(updates))
        if wave in (6, 14):
            batches.append(())  # A second terminal requests the current queue.
    return {"Grocery shelf replenishment rounds": (initial, k, tuple(batches))}


def _leaders(scores, ceiling, k):
    """Enumerate equal scores by increasing shelf ID, stopping at k."""
    find = scores.find
    leaders = []
    for score in range(ceiling, -1, -1):
        item = find(score)
        while item >= 0:
            leaders.append(item)
            if len(leaders) == k:
                return tuple(leaders)
            item = find(score, item + 1)
    raise ValueError("k exceeds the number of shelves")


class _ShelfQueue:
    __slots__ = ("scores", "ceiling", "k", "reply")

    def __init__(self, initial, k):
        self.k = k
        self.reply = None
        self.ceiling = max(initial)
        if 4 * k <= len(initial) and self.ceiling <= 255 and min(initial) >= 0:
            self.scores = bytearray(initial)
        else:
            self.scores = list(initial)

    def apply(self, batch):
        if not batch and self.reply is not None:
            return self.reply

        scores = self.scores
        changes = iter(batch)
        if type(scores) is bytearray:
            ceiling = self.ceiling
            try:
                for item, value in changes:
                    scores[item] = value
                    if value > ceiling:
                        ceiling = value
            except (ValueError, OverflowError):
                # The value did not fit in a byte. Keep all earlier writes
                # and consume the remaining updates through the same iterator.
                scores = self.scores = list(scores)
                scores[item] = value
            else:
                self.ceiling = ceiling
                self.reply = _leaders(scores, ceiling, self.k)
                return self.reply

        for item, value in changes:
            scores[item] = value
        order = sorted(range(len(scores)), key=scores.__getitem__, reverse=True)
        self.reply = tuple(order[:self.k])
        return self.reply


def special(initial, k):
    return _ShelfQueue(initial, k)
