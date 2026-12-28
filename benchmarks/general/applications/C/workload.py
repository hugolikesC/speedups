"""Rank grocery shelves by the number of units needed to fill them."""

from heapq import nlargest
from random import Random


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    aisles, width = 25, 120
    n = aisles * width
    carton = tuple((4, 6, 8, 12)[draw(4)] for _ in range(n))
    capacity = tuple(pack * (1 + draw(8)) for pack in carton)
    # Small gaps are more common than nearly empty shelves.
    initial = tuple(min(draw(c + 1), draw(c + 1)) for c in capacity)
    gaps = list(initial)
    batches = [()]
    for _ in range(59):
        kind = draw(10)
        changes = []
        if kind < 7:
            # One basket with at most one line per available shelf.
            seen = set()
            for _ in range(1 + draw(5)):
                i = draw(n)
                if i in seen or gaps[i] == capacity[i]:
                    continue
                seen.add(i)
                gaps[i] = min(capacity[i], gaps[i] + 1 + draw(3))
                changes.append((i, gaps[i]))
        elif kind < 9:
            # An aisle worker prioritizes full cartons that can be unloaded.
            # The store-wide display uses missing units across all aisles.
            first = width * draw(aisles)
            aisle = range(first, first + width)
            picks = sorted(aisle, key=lambda i: gaps[i] // carton[i], reverse=True)
            for i in picks[:1 + draw(3)]:
                if gaps[i] >= carton[i]:
                    gaps[i] %= carton[i]
                    changes.append((i, gaps[i]))
        # Otherwise the display refreshes with no new activity.
        batches.append(tuple(changes))
    return {"Grocery shelf replenishment board": (initial, 20, tuple(batches))}


def _byte_leaders(scores, k, ceiling):
    # Storage order is the tie breaker. Each search resumes after its last hit.
    chosen = []
    find = scores.find
    for score in range(ceiling, -1, -1):
        i = find(score)
        while i >= 0:
            chosen.append(i)
            if len(chosen) == k:
                return tuple(chosen)
            i = find(score, i + 1)
    raise AssertionError("Expected at least k shelves")


class _Board:
    __slots__ = ("scores", "k", "shown")

    def __init__(self, initial, k):
        try:
            self.scores = bytearray(initial)
        except (ValueError, OverflowError):
            self.scores = list(initial)
        self.k = k
        self.shown = ()

    def apply(self, batch):
        shown = self.shown
        if shown and not batch:
            return shown
        scores = self.scores
        refresh = not shown
        if shown:
            last = shown[-1]
            cutoff = scores[last]
            ceiling = scores[shown[0]]
        else:
            ceiling = max(scores)

        for i, new in batch:
            old = scores[i]
            if old == new:
                continue
            if not refresh:
                # An item below the old cutoff both before and after the
                # edit cannot by itself change the displayed order.
                higher = new if new > old else old
                if higher > cutoff or (higher == cutoff and i <= last):
                    refresh = True

            if not 0 <= new <= 255 and type(scores) is bytearray:
                scores = self.scores = list(scores)
            scores[i] = new
            if new > ceiling:
                ceiling = new

        if refresh:
            if type(scores) is bytearray:
                self.shown = _byte_leaders(scores, self.k, ceiling)
            else:
                ids = range(len(scores))
                self.shown = tuple(nlargest(self.k, ids, key=scores.__getitem__))
        return self.shown


def special(initial, k):
    return _Board(initial, k)
