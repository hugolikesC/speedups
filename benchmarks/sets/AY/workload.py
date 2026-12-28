"""A live board of the most delayed transit stops."""

from random import Random


def cases(seed):
    """Simulate stop forecasts, in whole minutes relative to the timetable."""
    random = Random(seed).random

    def draw(n):
        return int(random() * n)

    routes = 144 + draw(49)
    stops = 24
    k = 24 + draw(17)
    delay = []
    offset = draw(32)
    for route in range(routes):
        base = 12 + draw(5) if route % 32 == offset else draw(7) - 2
        delay.extend(base + draw(3) - 1 for _ in range(stops))
    spec = (tuple(delay), k)
    ids = range(len(delay))

    # Two incidents, each followed by a partial or complete recovery.
    starts = (12 + draw(7), 49 + draw(7))
    ends = tuple(t + 13 + draw(10) for t in starts)
    requests = []
    for t in range(80 + draw(17)):
        if t in starts:
            width = routes // 8 + draw(routes // 8 + 1)
            first = draw(routes - width + 1)
            severity = 12 + draw(9)
            holds = []
            for route in range(first, first + width):
                extra = severity + draw(5) - 2
                holds.extend((route * stops + s, extra) for s in range(stops))
            batch = tuple((i, delay[i] + extra) for i, extra in holds)
        elif t in ends:
            batch = tuple((i, max(-3, delay[i] - extra)) for i, extra in holds)
        elif t == 0 or draw(16) == 0:
            batch = ()
        else:
            # Dispatchers usually revise a leading stop and its neighbors.
            focus = draw(10)
            if focus < 9:
                order = sorted(ids, key=delay.__getitem__, reverse=True)
                anchor = order[draw(k) + (k if focus >= 7 else 0)]
            else:
                anchor = draw(len(delay))
            width = 1 + draw(5)
            route_start = anchor - anchor % stops
            first = max(route_start, anchor - draw(width))
            first = min(first, route_start + stops - width)
            change = draw(7) - 4
            batch = tuple((i, max(-3, delay[i] + change))
                          for i in range(first, first + width))
        for i, value in batch:
            delay[i] = value
        requests.append(batch)
    return {"transit-delays": (spec, requests)}


class _DelayBoard:
    def __init__(self, spec):
        initial, self.k = spec
        n = len(initial)
        # Smaller keys come first. One minute outweighs any ID difference.
        self.rank = [i - n * d for i, d in enumerate(initial)]
        self._refill()

    def _refill(self):
        self.head = sorted(range(len(self.rank)), key=self.rank.__getitem__)[:2 * self.k]
        self.answer = tuple(self.head[:self.k])

    def apply(self, request):
        if not request:
            return self.answer
        rank = self.rank
        n = len(rank)
        head = self.head
        # Freeze the old boundary until all updates are committed. Every
        # key at or below it was in head before this batch.
        cutoff = rank[head[-1]]
        kept = len(head)
        dirty = False
        for i, delay in request:
            old = rank[i]
            new = i - n * delay
            if old == new:
                continue
            rank[i] = new
            if old <= cutoff:
                dirty = True
                if new > cutoff:
                    kept -= 1
            elif new <= cutoff:
                dirty = True
                head.append(i)
                kept += 1

        if kept < self.k:
            self._refill()
        elif dirty:
            # The first kept entries after sorting are the exact global
            # prefix through cutoff. Drop demotions and limit the reserve.
            head.sort(key=rank.__getitem__)
            del head[min(kept, 2 * self.k):]
            self.answer = tuple(head[:self.k])
        return self.answer


def special(spec):
    return _DelayBoard(spec)
