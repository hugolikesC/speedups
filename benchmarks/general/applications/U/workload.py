"""Rank short carton-label print orders during one dispatch review."""

from heapq import heapify, heappop
from random import Random


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    presses = 6 + pick(5)
    n = presses * (48 + pick(17)) + pick(presses)
    k = 2 * presses
    pickup = [55 + 60 * wave + 5 * pick(3) for wave in range(8)]
    material = []
    truck = []
    work = []
    for _ in range(n):
        material.append(pick(5))
        truck.append(pick(8))
        printing = 2 + pick(11)
        finishing = 5 * (1 + pick(9))
        work.append(printing + finishing)

    # Negative slack in minutes, using a common planning time.
    initial = tuple(minutes - pickup[t] for minutes, t in zip(work, truck))
    batches = [()]  # The dispatcher needs the opening list immediately.

    # A revised handling estimate applies to every lot using one stock.
    stock = pick(5)
    extra = 1 + pick(4)
    revision = []
    for i, m in enumerate(material):
        if m == stock:
            work[i] += extra
            revision.append((i, work[i] - pickup[truck[i]]))
    batches.append(tuple(revision))

    # The loading dock exchanges the first two collection slots.
    pickup[0], pickup[1] = pickup[1], pickup[0]
    batches.append(tuple((i, work[i] - pickup[t])
                         for i, t in enumerate(truck) if t < 2))

    # A small rush consignment moves from later trucks to the first departure.
    later = [i for i, t in enumerate(truck) if t >= 2]
    rush = []
    for _ in range(min(len(later), 4 + pick(7))):
        i = later.pop(pick(len(later)))
        rush.append((i, work[i] - pickup[1]))
    batches.append(tuple(rush))
    return {"Carton label press dispatch": (initial, k, tuple(batches))}


class _Board:
    __slots__ = ("ranks", "k", "capacity", "leaders", "answer")

    def __init__(self, initial, k):
        n = len(initial)
        # Ascending keys encode descending priority with ascending ID ties.
        self.ranks = [i - score * n for i, score in enumerate(initial)]
        self.k = k
        self.capacity = min(n, 2 * k)
        self.leaders = []
        self.answer = None

    def apply(self, batch):
        keys = self.ranks
        n = len(keys)
        old = self.leaders
        if not old:
            for i, score in batch:
                keys[i] = i - score * n
            candidates = keys.copy()
        elif not batch:
            return self.answer
        else:
            cutoff = old[-1]
            entered = []
            removed = False
            for i, score in batch:
                rank = i - score * n
                prior = keys[i]
                if rank == prior:
                    continue
                keys[i] = rank
                if prior <= cutoff:
                    removed = True
                if rank <= cutoff:
                    entered.append(rank)
            if not removed and not entered:
                return self.answer

            # Nothing omitted here can beat a rank at or below the old cutoff.
            candidates = [r for r in old if keys[r % n] == r]
            candidates.extend(entered)
            if len(candidates) < self.k:
                candidates = keys.copy()

        limit = self.capacity
        if len(candidates) > 4 * limit:
            heapify(candidates)
            leaders = [heappop(candidates) for _ in range(limit)]
        else:
            candidates.sort()
            del candidates[limit:]
            leaders = candidates
        self.leaders = leaders
        self.answer = tuple(r % n for r in leaders[:self.k])
        return self.answer


def special(initial, k):
    return _Board(initial, k)
