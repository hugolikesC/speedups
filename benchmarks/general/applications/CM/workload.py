"""Online shelf replenishment queue for a store with eight departments."""

from collections import defaultdict
from random import Random


def cases(seed):
    random = Random(seed).random

    def draw(n):
        return int(random() * n)

    width = 400 + draw(100)
    size = 8 * width
    pack_sizes = (4, 6, 8, 10, 12, 16)
    packs = [pack_sizes[draw(len(pack_sizes))] for _ in range(size)]
    target = [p * (1 + draw(3)) for p in packs]
    stock = [0 if draw(20) == 0 else t + draw(p + 1) - draw((t + p) // 2 + 1)
             for t, p in zip(target, packs)]
    initial = tuple(t - s for t, s in zip(target, stock))
    batches = [()]  # Opening view before the first stock count.

    def sales(department, periods, low, high):
        for _ in range(periods):
            changes = {}
            for _ in range(low + draw(high - low + 1)):
                # Half of the checkout lines come from a busy department.
                i = department * width + draw(width) if draw(2) else draw(size)
                if stock[i]:
                    stock[i] = max(0, stock[i] - 1 - draw(3))
                    changes[i] = target[i] - stock[i]
            # Repeated purchases give one replacement in first-scan order.
            batches.append(tuple(changes.items()))

    def aisle(department, action):
        changes = []
        for i in range(department * width, (department + 1) * width):
            if action == 'count':
                stock[i] = max(0, stock[i] + draw(5) - 2)
            elif action == 'refill':
                if stock[i] >= target[i]:
                    continue
                stock[i] += packs[i]
            elif action == 'display':
                target[i] += packs[i]
            else:  # Take down the extra display.
                target[i] -= packs[i]
            changes.append((i, target[i] - stock[i]))
        batches.append(tuple(changes))

    opening = draw(8)
    featured = (opening + 1 + draw(7)) % 8
    evening = (featured + 1 + draw(7)) % 8
    aisle(opening, 'count')
    aisle(opening, 'refill')
    sales(opening, 6, 3, 16)
    sales(opening, 8, 140, 300)
    aisle(opening, 'refill')
    aisle(featured, 'display')
    sales(featured, 5, 25, 64)
    batches.append(())
    sales(evening, 8, 180, 400)
    aisle(evening, 'refill')
    aisle(featured, 'remove')
    sales(evening, 6, 5, 24)
    aisle(evening, 'count')
    batches.append(())
    return {'Shelf replenishment across a trading day': (initial, 32, tuple(batches))}


class _Queue:
    __slots__ = ('scores', 'groups', 'k', 'cutoff', 'answer')

    def __init__(self, initial, k):
        self.scores = list(initial)
        groups = defaultdict(set)
        for item, score in enumerate(initial):
            groups[score].add(item)
        self.groups = groups
        self.k = k
        self.cutoff = 0
        self.answer = None

    def apply(self, batch):
        scores, groups = self.scores, self.groups
        cutoff = self.cutoff
        refresh = self.answer is None
        for item, new in batch:
            old = scores[item]
            if new == old:
                continue
            scores[item] = new
            source = groups[old]
            source.remove(item)
            if not source:
                del groups[old]
            groups[new].add(item)
            if old >= cutoff or new >= cutoff:
                refresh = True

        if refresh:
            ranked = []
            for score in sorted(groups, reverse=True):
                ranked.extend(sorted(groups[score]))
                if len(ranked) >= self.k:
                    self.cutoff = score
                    break
            self.answer = tuple(ranked[:self.k])
        return self.answer


def special(initial, k):
    return _Queue(initial, k)
