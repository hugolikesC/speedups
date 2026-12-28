"""A chain-wide queue of store items needing replenishment."""

from random import Random


_ITEMS = 128
_OUT = 3


def _priority(item, units):
    if units == 0:
        return 4 if item % 16 == 0 else _OUT
    if units == 1:
        return 2
    return 1 if units <= 3 else 0


def cases(seed):
    random = Random(seed).random

    def draw(n):
        return int(random() * n)

    stores = 48 + draw(17)
    n = stores * _ITEMS
    stock = [draw(13) for _ in range(n)]
    initial = tuple(_priority(i, u) for i, u in enumerate(stock))
    requests = [()]
    for _ in range(75 + draw(21)):
        event = draw(12)
        if event == 0:
            requests.append(())
            continue

        if event <= 5:  # A checkout basket, combining repeated purchases.
            base = draw(stores) * _ITEMS
            basket = {}
            for _ in range(1 + draw(12)):
                i = base + draw(_ITEMS)
                stock[i] = max(0, stock[i] - 1)
                basket[i] = _priority(i, stock[i])
            requests.append(tuple(basket.items()))
            continue

        if event <= 7:  # Restock low shelves in a run of aisles.
            width = 16 * (1 + draw(4))
            start = draw(stores) * _ITEMS + 16 * draw(1 + (_ITEMS - width) // 16)
            ids = range(start, start + width)
            for i in ids:
                if stock[i] <= 3:
                    stock[i] = 6 + draw(7)
        else:  # Recount a product chain-wide or reconcile a group of stores.
            if event <= 9:
                ids = range(draw(_ITEMS), n, _ITEMS)
            else:
                count = 1 + draw(6)
                start = draw(stores - count + 1) * _ITEMS
                ids = range(start, start + count * _ITEMS)
            for i in ids:
                stock[i] = draw(13)
        requests.append(tuple((i, _priority(i, stock[i])) for i in ids))

    return {"store-stockouts": ((initial, 64), requests)}


class _Queue:
    def __init__(self, spec):
        initial, self.k = spec
        self.scores = list(initial)
        self.above = {i for i, value in enumerate(initial) if value > _OUT}
        self.tied = initial.count(_OUT)
        self.answer = self._rank()

    def _rank(self):
        scores, k = self.scores, self.k
        if len(self.above) + self.tied < k:
            # The boundary has dropped into the lower, unindexed tiers.
            return tuple(sorted(range(len(scores)), key=scores.__getitem__,
                                reverse=True)[:k])

        # Stable second sort preserves ID order even for nonstandard scores.
        ids = sorted(self.above)
        ids.sort(key=scores.__getitem__, reverse=True)
        if len(ids) >= k:
            return tuple(ids[:k])

        # The count guarantees success. Scan disjoint spans in ascending ID.
        pos = -1
        for _ in range(k - len(ids)):
            pos = scores.index(_OUT, pos + 1)
            ids.append(pos)
        return tuple(ids)

    def apply(self, request):
        scores, above, tied = self.scores, self.above, self.tied
        edge = self.answer[-1]
        cutoff = scores[edge]
        dirty = False
        for i, new in request:
            old = scores[i]
            if old == new:
                continue
            scores[i] = new
            if old > _OUT:
                above.remove(i)
            elif old == _OUT:
                tied -= 1
            if new > _OUT:
                above.add(i)
            elif new == _OUT:
                tied += 1

            # Compare both endpoints to the *previous* last winner.
            if not dirty and (old > cutoff or new > cutoff or
                              (i <= edge and (old == cutoff or new == cutoff))):
                dirty = True
        self.tied = tied
        if dirty:
            self.answer = self._rank()
        return self.answer


def special(spec):
    return _Queue(spec)
