"""Live quiz standings while small batches of answers are reviewed."""

from random import Random


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    n = 4096 + draw(4097)
    k = 10 + draw(16)
    initial = tuple(draw(1 << 24).bit_count() for _ in range(n))
    scores = list(initial)
    everyone = list(range(n))
    priority = sorted(everyone, key=initial.__getitem__, reverse=True)[:4 * k]
    requests = [(), ()]

    for _ in range(12):
        requests.extend([()] * (4 + draw(2)))
        for packet in range(1 + draw(3)):
            pool = priority if packet == 0 else everyone
            changes = []
            for j in range(1 + draw(8)):
                # A partial shuffle samples without replacement in each packet.
                p = j + draw(len(pool) - j)
                pool[j], pool[p] = pool[p], pool[j]
                i = pool[j]
                delta = (1, 1, 1, 0, -1)[draw(5)]
                scores[i] = min(24, max(0, scores[i] + delta))
                changes.append((i, scores[i]))
            requests.append(tuple(changes))

    requests.extend([(), ()])
    return {"quiz-standings": ((initial, k), requests)}


class _Standings:
    """Keep a small exact prefix and certify it with a fixed rank boundary."""

    def __init__(self, spec):
        initial, self.k = spec
        self.scores = list(initial)
        self.width = min(len(initial), self.k + 16)
        self._refill()

    def _refill(self):
        # Stable sorting keeps the smaller ID first on equal scores.
        scores = self.scores
        ids = sorted(range(len(scores)), key=scores.__getitem__, reverse=True)
        ranks = [(-scores[i], i) for i in ids[:self.width]]
        self.pool = set(ranks)
        self.boundary = ranks[-1]
        self._publish(ranks)

    def _publish(self, ranks):
        self.cutoff = ranks[self.k - 1]
        self.answer = tuple(i for _, i in ranks[:self.k])

    def apply(self, request):
        if not request:
            return self.answer

        scores, pool = self.scores, self.pool
        boundary, cutoff = self.boundary, self.cutoff
        floor = -boundary[0]
        dirty = False
        for i, score in request:
            old = scores[i]
            if score == old:
                continue
            scores[i] = score
            if old < floor and score < floor:
                continue

            before, after = (-old, i), (-score, i)
            if before <= boundary:
                pool.remove(before)
            if after <= boundary:
                pool.add(after)
            if before <= cutoff or after <= cutoff:
                dirty = True

        if dirty or len(pool) > 2 * self.width:
            if len(pool) < self.k:
                self._refill()
            else:
                ranks = sorted(pool)
                if len(ranks) > self.width:
                    self.pool = set(ranks[:self.width])
                    self.boundary = ranks[self.width - 1]
                if dirty:
                    self._publish(ranks)
        return self.answer


def special(spec):
    return _Standings(spec)
