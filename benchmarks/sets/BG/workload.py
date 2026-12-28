"""Event discovery ranked by smoothed positive review percentages."""

from random import Random


def cases(seed):
    random = Random(seed).random

    def draw(n):
        return int(random() * n)

    groups = []
    category = []
    typical = []
    weight = []
    rate = []
    votes = []
    positive = []

    def rating(i):
        g = category[i]
        total = votes[i] + weight[g]
        points = 100 * positive[i] + typical[g] * weight[g]
        return (points + total // 2) // total

    for g in range(72 + draw(25)):
        typical.append(60 + draw(26))
        weight.append(8 + draw(25))
        start = len(category)
        group = range(start, start + 64 + draw(65))
        groups.append(group)
        for i in group:
            category.append(g)
            rate.append(typical[g] + draw(15) + draw(15) - 14)
            votes.append(8 + draw(193))
            positive.append((votes[i] * rate[i] + 50) // 100)

    n = len(category)
    count = len(groups)
    initial = tuple(rating(i) for i in range(n))
    featured = [max(group, key=initial.__getitem__) for group in groups]
    k = 48 + draw(81)
    refresh = (18 + draw(6), 42 + draw(6), 66 + draw(6))
    requests = []
    for step in range(82 + draw(17)):
        edits = []
        if step in refresh:
            # The middle calibration covers the whole catalogue.
            start = draw(count)
            span = count if step == refresh[1] else count // 3 + draw(count // 3)
            for offset in range(span):
                g = (start + offset) % count
                weight[g] = 8 + draw(25)
                edits.extend((i, rating(i)) for i in groups[g])
        elif step and draw(10):
            group = groups[draw(count)]
            seen = set()
            for _ in range(1 + draw(4 if draw(3) else 12)):
                source = draw(4)
                if source == 0:
                    i = featured[draw(count)]
                elif source == 1:
                    i = group[draw(len(group))]
                else:
                    i = draw(n)
                if i in seen:
                    continue
                seen.add(i)
                for _ in range(1 + draw(5)):
                    votes[i] += 1
                    positive[i] += int(draw(100) < rate[i])
                edits.append((i, rating(i)))
        requests.append(tuple(edits))
    return {"event-ratings": ((initial, k), requests)}


class _Board:
    """Keep an exact prefix of the ranking with spare places for demotions."""

    def __init__(self, spec):
        initial, self.k = spec
        self.scores = list(initial)
        self._refill()

    def _refill(self):
        # Estimate a low score threshold. Include every tie at that score.
        scores, k = self.scores, self.k
        stride = max(1, k // 8)
        sample = sorted(scores[::stride], reverse=True)
        floor = sample[(min(3 * k, len(scores)) - 1) // stride]
        ids = [i for i, value in enumerate(scores) if value >= floor]
        if len(ids) < k:
            ids = list(range(len(scores)))
        self._rank(ids)

    def _rank(self, ids):
        # Incoming IDs are ascending, so stable sorting resolves ties.
        scores, k = self.scores, self.k
        ids.sort(key=scores.__getitem__, reverse=True)
        kept = ids[:2 * k]
        self.pool = set(kept)
        self.last = kept[-1]
        self.floor = scores[self.last]
        self.reply = tuple(kept[:k])

    def apply(self, request):
        if not request:
            return self.reply
        scores, pool = self.scores, self.pool
        floor, last = self.floor, self.last
        cutoff = scores[self.reply[-1]]
        dirty = False
        for i, value in request:
            old = scores[i]
            scores[i] = value
            if old < floor and value < floor:
                continue
            if old == value:
                continue
            # Use the pre-batch boundary even if the boundary event changes.
            if value > floor or (value == floor and i <= last):
                pool.add(i)
            else:
                pool.discard(i)
            if old >= cutoff or value >= cutoff:
                dirty = True

        if len(pool) < self.k:
            self._refill()
        elif dirty or len(pool) > 3 * self.k:
            self._rank(sorted(pool))
        return self.reply


def special(spec):
    return _Board(spec)
