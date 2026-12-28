"""Rank gaps between consecutive vehicles for a transit dispatch display."""

from random import Random


_LABEL = "Transit dispatch by excess headway"


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    # Each direction reports at six timing points. One tick is 15 seconds.
    directions, points = 256, 6
    targets = tuple(4 * (5 + draw(11)) for _ in range(directions))
    gaps = []
    for _ in targets:
        drift = draw(14) - draw(9)
        for _ in range(points):
            gaps.append(drift + draw(5) - 2)
    initial = tuple(gaps)

    batches = []
    missed = 6 + draw(36)
    for refresh in range(48):
        if refresh == missed:
            batches.append(())
            continue

        # Sample reporting directions without replacement, in receipt order.
        reports = 12 + draw(17)
        seen = set()
        batch = []
        while len(seen) < reports:
            direction = draw(directions)
            if direction in seen:
                continue
            seen.add(direction)
            new_pair = draw(10) == 0
            shift = draw(5) - 2
            baseline = draw(14) - draw(9) if new_pair else 0
            for point in range(points):
                i = points * direction + point
                if new_pair:
                    estimate = baseline + draw(5) - 2
                else:
                    estimate = gaps[i] + shift + draw(3) - 1
                # A forecast gap cannot be less than one tick.
                gaps[i] = max(1 - targets[direction], estimate)
                batch.append((i, gaps[i]))
        batches.append(tuple(batch))
    return {_LABEL: (initial, 24, tuple(batches))}


class _Dispatch:
    def __init__(self, initial, k):
        self.scores = list(initial)
        self.k = k
        self._rebuild()

    def _rebuild(self):
        scores = self.scores
        order = sorted(range(len(scores)), key=scores.__getitem__, reverse=True)
        self._retain(order)

    def _retain(self, order):
        k, scores = self.k, self.scores
        self.answer = tuple(order[:k])
        n = len(scores)
        if 2 * k >= n:
            self.pool = None
            return

        # Smaller packed keys are better. One score tick outweighs all ID ties.
        pool = {i: i - n * scores[i] for i in order[:2 * k]}
        last = order[2 * k - 1]
        self.floor = scores[last]
        self.limit = pool[last]
        self.pool = pool

    def apply(self, batch):
        if not batch:
            return self.answer
        scores, pool = self.scores, self.pool
        n = len(scores)
        if pool is None or len(batch) * 2 >= n:
            for i, value in batch:
                scores[i] = value
            self._rebuild()
            return self.answer

        # Keep exactly the IDs meeting the fixed cutoff, even after demotions.
        floor, limit = self.floor, self.limit
        changed = False
        for i, value in batch:
            old = scores[i]
            if value == old:
                continue
            scores[i] = value
            if value < floor and old < floor:
                continue
            key = i - n * value
            if key <= limit:
                pool[i] = key
                changed = True
            elif pool.pop(i, None) is not None:
                changed = True

        if changed:
            if len(pool) < self.k:
                self._rebuild()
            else:
                order = sorted(pool, key=pool.__getitem__)
                if len(order) > 3 * self.k:
                    self._retain(order)
                else:
                    self.answer = tuple(order[:self.k])
        return self.answer


def special(initial, k):
    return _Dispatch(initial, k)
