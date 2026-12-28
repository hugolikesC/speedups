"""Recent video views, with batched corrections to nearby episodes."""

from random import Random


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    # IDs for one series are contiguous. Four featured series occupy
    # separate regions of the library and compete for three shelves.
    episodes = 32
    region = (48 + pick(17)) * episodes
    n, k = 4 * region, 3 * episodes
    views = [pick(240) for _ in range(n)]
    featured = []
    for part, base in enumerate((680, 650, 620, 600)):
        first = part * region + episodes * pick(region // episodes)
        featured.extend(range(first, first + episodes))
        views[first:first + episodes] = [base + pick(48) for _ in range(episodes)]

    spec = (tuple(views), k)
    requests = []
    remaining = 0
    for step in range(80 + pick(17)):
        if step % 17 == 0:
            requests.append(())
            continue

        # Follow the higher ranked of two clips on the featured chart.
        if not remaining:
            chart = sorted(featured, key=views.__getitem__, reverse=True)
            anchor = chart[min(pick(k), pick(k))]
            first = anchor - anchor % episodes
            remaining = 2 + pick(5)
        remaining -= 1
        width = 1 + pick(1 + pick(16))
        start = max(first, min(anchor - pick(width), first + episodes - width))
        edits = {}
        for i in range(start, start + width):
            # New views, expired views and occasional unchanged recounts.
            edits[i] = max(0, views[i] + pick(19) - 9)

        # An independent report can include a large audience spike.
        if pick(3) == 0:
            i = pick(n)
            if i not in edits:
                edits[i] = 620 + pick(61) if pick(5) == 0 else views[i] + 1 + pick(8)
        requests.append(tuple(edits.items()))
        for i, count in edits.items():
            views[i] = count

    return {"video-charts": (spec, requests)}


class _Chart:
    def __init__(self, spec):
        initial, self.k = spec
        self.shift = (len(initial) - 1).bit_length()
        # Smaller keys rank first. An ID fits below one score step.
        self.keys = [i - (score << self.shift) for i, score in enumerate(initial)]
        self.capacity = min(len(initial), self.k + max(8, self.k // 8))
        self._refill()

    def _refill(self):
        best = sorted(self.keys)[:self.capacity]
        self.limit = best[-1]
        mask = (1 << self.shift) - 1
        self.front = [key & mask for key in best]
        self.answer = tuple(self.front[:self.k])

    def apply(self, request):
        if not request:
            return self.answer
        keys, shift = self.keys, self.shift
        front, limit = self.front, self.limit
        dirty = False
        for i, score in request:
            old = keys[i]
            new = i - (score << shift)
            if old == new:
                continue
            keys[i] = new
            # At batch entry, membership is exactly key <= limit.
            # Each ID occurs at most once, so defer removing demotions.
            if old <= limit:
                dirty = True
            elif new <= limit:
                front.append(i)
                dirty = True

        if not dirty:
            return self.answer
        front.sort(key=keys.__getitem__)
        if keys[front[self.k - 1]] > limit:
            self._refill()
            return self.answer

        while keys[front[-1]] > limit:
            front.pop()
        if len(front) > self.capacity:
            del front[self.capacity:]
            self.limit = keys[front[-1]]
        self.answer = tuple(front[:self.k])
        return self.answer


def special(spec):
    return _Chart(spec)
