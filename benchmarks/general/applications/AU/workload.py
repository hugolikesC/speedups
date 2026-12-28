"""Update a store refill list after each inventory feed."""

from collections import defaultdict
from random import Random


def cases(seed):
    random = Random(seed).random

    def draw(n):
        return int(random() * n)

    n = 3600
    pack = tuple((2, 3, 4, 6, 8, 12)[draw(6)] for _ in range(n))
    target = tuple(p * (2 + draw(5)) for p in pack)
    stock = [draw(t + p + 1) for t, p in zip(target, pack)]
    initial = tuple(t - s for t, s in zip(target, stock))

    def sample(count):
        pool = list(range(n))
        for _ in range(count):
            pos = draw(len(pool))
            item = pool[pos]
            pool[pos] = pool[-1]
            pool.pop()
            yield item

    def post(ids, change):
        batch = []
        for item in ids:
            stock[item] = max(0, stock[item] + change(item))
            batch.append((item, target[item] - stock[item]))
        return tuple(batch)

    def delivery(item):
        missing = target[item] - stock[item]
        size = pack[item]
        return ((missing + size - 1) // size) * size

    def recount(_):
        return draw(5) - 2

    def sale(item):
        return -1 - draw(pack[item])

    batches = []
    for _ in range(5):
        # The morning manifest is in shelf order. Other feeds use posting order.
        arrivals = (i for i in range(n) if stock[i] < target[i] and draw(10) < 6)
        batches.append(post(arrivals, delivery))
        batches.append(post(sample(80 + draw(41)), recount))
        batches.append(())
        batches.append(post(sample(6 + draw(13)), sale))
        batches.append(post(sample(10 + draw(13)), sale))
        batches.append(post(sample(4 + draw(9)), lambda _: 1 + draw(2)))
        batches.append(post(sample(900 + draw(601)), sale))
        batches.append(post(sample(120 + draw(81)), recount))
    return {"Store refill priorities across daily stock updates": (initial, 30, tuple(batches))}


class _RefillList:
    def __init__(self, initial, k):
        self.k = k
        self.values = list(initial)
        self.groups = defaultdict(set)
        for item, score in enumerate(initial):
            self.groups[score].add(item)
        self.order = None
        self.reply = None

    def apply(self, batch):
        groups = self.groups
        values = self.values
        dirty = self.reply is None
        if not dirty:
            last = self.reply[-1]
            cutoff = values[last]

        for item, new in batch:
            old = values[item]
            if new == old:
                continue
            # Test both ranks against the boundary from before this batch.
            if not dirty and (old > cutoff or new > cutoff or
                              (item <= last and (old == cutoff or new == cutoff))):
                dirty = True
            before = groups[old]
            before.remove(item)
            if not before:
                del groups[old]
                self.order = None
            after = groups[new]
            if not after:
                self.order = None
            after.add(item)
            values[item] = new

        if dirty:
            if self.order is None:
                self.order = sorted(groups, reverse=True)
            leading = []
            for score in self.order:
                leading.extend(sorted(groups[score]))
                if len(leading) >= self.k:
                    break
            self.reply = tuple(leading[:self.k])
        return self.reply


def special(initial, k):
    return _RefillList(initial, k)
