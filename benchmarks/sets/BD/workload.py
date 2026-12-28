"""Cumulative outbound pallet counts with staggered campaign resets."""

from random import Random


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    aisles = 12 + draw(5)
    waves = 76 + draw(17)
    k = 32 + 16 * draw(4)
    width = 512
    n = aisles * width

    # One frequently picked SKU per block of 16 storage locations.
    popular = [base + draw(16) for base in range(0, n, 16)]
    counts = [draw(40) for _ in range(n)]
    for i in popular:
        counts[i] = 40 + draw(21)
    spec = (tuple(counts), k)

    campaigns = list(range(aisles))
    rollover = 9 + draw(5)
    requests = []
    for wave in range(waves):
        batch = {}
        if wave == rollover:
            start = width * campaigns.pop(draw(len(campaigns)))
            for i in range(start, start + width):
                batch[i] = 0
            rollover += 10 + draw(6)

        # Every tenth wave is a status poll. A rollover can still be due.
        if wave % 10:
            for _ in range(40 + draw(201)):
                i = draw(n) if draw(4) else popular[draw(len(popular))]
                batch[i] = batch.get(i, counts[i]) + 1 + draw(3)
        for i, count in batch.items():
            counts[i] = count
        requests.append(tuple(batch.items()))

    return {"warehouse-movers": (spec, requests)}


class _Movers:
    def __init__(self, spec):
        initial, self.k = spec
        self.scores = list(initial)
        self.target = min(len(initial), self.k + (self.k + 1) // 2)
        self._refill()

    def _refill(self):
        scores = self.scores
        if len(scores) >= 4 * self.target:
            # Even this subset has target scores at least as high as low.
            low = sorted(scores[::4])[-self.target]
            ids = [i for i, score in enumerate(scores) if score >= low]
        else:
            ids = list(range(len(scores)))
        return self._rank(ids, True)

    def _rank(self, ids, reset):
        # Input IDs are ascending. The stable sort preserves that order on ties.
        ids.sort(key=self.scores.__getitem__, reverse=True)
        if reset:
            self.edge = ids[self.target - 1]
            self.floor = self.scores[self.edge]
            self.pool = set(ids[:self.target])
        self.reply = tuple(ids[:self.k])
        return self.reply

    def apply(self, request):
        if not request:
            return self.reply
        scores, pool = self.scores, self.pool
        floor, edge = self.floor, self.edge
        kth = scores[self.reply[-1]]
        dirty = False
        for i, new in request:
            old = scores[i]
            scores[i] = new
            if (old < floor and new < floor) or old == new:
                continue
            # The boundary is a frozen pair, even if SKU edge itself moves.
            if new > floor or (new == floor and i <= edge):
                pool.add(i)
            else:
                pool.discard(i)
            if old >= kth or new >= kth:
                dirty = True

        if len(pool) < self.k:
            return self._refill()
        trim = len(pool) > 2 * self.k
        if dirty or trim:
            return self._rank(sorted(pool), trim)
        return self.reply


def special(spec):
    return _Movers(spec)
