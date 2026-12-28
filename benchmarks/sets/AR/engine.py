"""Exact batch top-k with a bounded reserve below the visible cutoff."""


def make(spec):
    return _TopK(*spec)


class _TopK:
    def __init__(self, initial, k):
        self.scores = list(initial)
        self.k = k
        spare = max(32, k // 4)
        self.target = min(len(initial), k + spare)
        self.limit = min(len(initial), k + 2 * spare)
        self._rebuild()

    def _install(self, order):
        # Every unlisted ID ranks strictly below this fixed floor.
        scores = self.scores
        kept = order[:self.target]
        self.pool = {i: (scores[i] << 31) - i for i in kept}
        self.floor = self.pool[kept[-1]]
        self.floor_score = scores[kept[-1]]
        self.answer = tuple(kept[:self.k])

    def _rebuild(self):
        # Stable sort starts in increasing ID order, including for ties.
        order = sorted(range(len(self.scores)), key=self.scores.__getitem__,
                       reverse=True)
        self._install(order)

    def _insert_one(self, i, was_winner):
        # All other winners remain in order. An entrant displaces the last.
        answer, pool = self.answer, self.pool
        pos = answer.index(i) if was_winner else self.k - 1
        key = pool[i]
        if (was_winner and (pos == 0 or pool[answer[pos - 1]] > key)
                and (pos + 1 == self.k or pool[answer[pos + 1]] < key)):
            return
        ids = list(answer)
        ids.pop(pos)
        lo, hi = 0, len(ids)
        while lo < hi:
            mid = (lo + hi) // 2
            if pool[ids[mid]] > key:
                lo = mid + 1
            else:
                hi = mid
        ids.insert(lo, i)
        self.answer = tuple(ids)

    def apply(self, request):
        if not request:
            return self.answer

        scores, pool = self.scores, self.pool
        cutoff = pool[self.answer[-1]]
        floor, low = self.floor, self.floor_score
        hits = 0
        single = None
        for i, score in request:
            previous = scores[i]
            if previous == score:
                continue
            scores[i] = score
            if previous < low and score < low:
                continue

            old = pool.get(i)
            key = (score << 31) - i
            if key >= floor:
                pool[i] = key
            elif old is not None:
                del pool[i]

            # Both comparisons use the pre-batch cutoff, even if it moved.
            winner = old is not None and old >= cutoff
            if winner or key >= cutoff:
                hits += 1
                if hits == 1 and key >= cutoff:
                    single = i, winner

        count = len(pool)
        if not hits and count <= self.limit:
            return self.answer
        dense = 2 * len(request) >= len(scores) and 2 * count >= len(scores)
        if count < self.k or dense:
            self._rebuild()
        elif hits == 1 and single is not None and count <= self.limit:
            self._insert_one(*single)
        else:
            order = sorted(pool, key=pool.__getitem__, reverse=True)
            if count > self.limit:
                self._install(order)
            else:
                self.answer = tuple(order[:self.k])
        return self.answer
