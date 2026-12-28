"""Keep a shortlist of office floor zones due for refinishing."""

from bisect import bisect_left, insort
from collections import defaultdict
from random import Random


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    # Each floor has twelve zones, numbered in inspection order.
    floors = 24 * 10
    count = floors * 12
    age = [pick(52) for _ in range(count)]
    wear = [min(5, (weeks + pick(20)) // 12) for weeks in age]
    normal_use = [pick(5) for _ in range(count)]

    def forecast(i):
        return max(0, min(4, normal_use[i] + pick(3) - 1))

    use = [forecast(i) for i in range(count)]

    def priority(i):
        return 8 * wear[i] + 3 * use[i] + age[i]

    initial = tuple(priority(i) for i in range(count))
    batches = []
    for report in range(50):
        if report and report % 10 == 0:
            # Weekly age and traffic refresh for the entire portfolio.
            for i in range(count):
                age[i] += 1
                use[i] = forecast(i)
            changes = tuple((i, priority(i)) for i in range(count))
        elif report % 10 == 9:
            # The end-of-week report needs a list even without a new inspection.
            changes = ()
        else:
            base = 12 * pick(floors)
            remaining = list(range(base, base + 12))
            observed = []
            for _ in range(1 + pick(12)):
                i = remaining.pop(pick(len(remaining)))
                if pick(5) == 0:
                    age[i] = wear[i] = 0
                else:
                    wear[i] = max(0, min(5, wear[i] + pick(3) - 1))
                observed.append((i, priority(i)))
            changes = tuple(observed)
        batches.append(changes)
    return {"Floor refinishing priorities across office buildings": (initial, 40, tuple(batches))}


class _Shortlist:
    """Keep complete score groups down to a movable lower bound."""

    def __init__(self, initial, k):
        self.scores = list(initial)
        self.k = k
        self._rebuild()

    def _rebuild(self, floor=None):
        groups = defaultdict(list)
        if floor is not None:
            for i, score in enumerate(self.scores):
                if score >= floor:
                    groups[score].append(i)
            if sum(map(len, groups.values())) < self.k:
                groups.clear()
                floor = None
        if floor is None:
            for i, score in enumerate(self.scores):
                groups[score].append(i)
        self._publish(groups)

    def _publish(self, groups):
        # Scans and incremental insertions both keep equal scores in ID order.
        keep = {}
        leaders = []
        size = 0
        for score in sorted(groups, reverse=True):
            ids = groups[score]
            keep[score] = ids
            size += len(ids)
            room = self.k - len(leaders)
            if room:
                leaders.extend(ids[:room])
            if size >= 2 * self.k:
                break
        self.groups = keep
        self.size = size
        self.floor = score
        self.answer = tuple(leaders)
        self.cutoff = self.scores[leaders[-1]]

    def apply(self, batch):
        if not batch:
            return self.answer
        scores = self.scores
        if 8 * len(batch) >= len(scores):
            for i, new in batch:
                scores[i] = new
            self._rebuild(self.floor)
            return self.answer

        changed = False
        groups = self.groups
        floor = self.floor
        cutoff = self.cutoff
        for i, new in batch:
            old = scores[i]
            if old == new:
                continue
            scores[i] = new
            if old >= floor:
                ids = groups[old]
                ids.pop(bisect_left(ids, i))
                if not ids:
                    del groups[old]
                self.size -= 1
            if new >= floor:
                insort(groups.setdefault(new, []), i)
                self.size += 1
            if old >= cutoff or new >= cutoff:
                changed = True

        if self.size < self.k:
            self._rebuild()
        elif changed:
            self._publish(groups)
        return self.answer


def special(initial, k):
    return _Shortlist(initial, k)
