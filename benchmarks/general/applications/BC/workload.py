"""Next pickups at a tool rental depot."""

from bisect import bisect_left, insort
from collections import defaultdict
from random import Random


_CLOSED = -(10**12)


def cases(seed):
    random = Random(seed).random

    def draw(n):
        return int(random() * n)

    def appointment(day):
        # Contractors tend to pick up tools before or after their shift.
        part = draw(10)
        if part < 5:
            slot = draw(8)
        elif part < 7:
            slot = 8 + draw(28)
        else:
            slot = 36 + draw(8)
        return -(1440 * day + 420 + 15 * slot)

    n = 2000 + draw(1001)
    k = 12 + draw(21)
    initial = tuple(appointment(draw(10)) for _ in range(n))
    current = list(initial)
    batches = [()]

    def commit(changes):
        for i, score in changes:
            current[i] = score
        batches.append(tuple(changes))

    def review(day):
        # One desk review can move, confirm or cancel several bookings.
        ids = [i for i, score in enumerate(current) if -score // 1440 == day]
        changes = []
        for j in range(min(len(ids), 6 + draw(11))):
            p = j + draw(len(ids) - j)
            ids[j], ids[p] = ids[p], ids[j]
            changes.append((ids[j], _CLOSED if draw(5) == 0 else appointment(day)))
        commit(changes)

    for day in range(6):
        review(day)
        for hour in (8, 9, 12, 15, 16, 17, 18):
            stop = 1440 * day + 60 * hour
            changes = []
            for i, score in enumerate(current):
                if -score < stop:
                    # Close pickups and move deferred orders to a later day.
                    new = appointment(day + 1 + draw(2)) if draw(15) == 0 else _CLOSED
                    changes.append((i, new))
            commit(changes)
            if hour == 12:
                batches.append(())
        review(day + 1)
    return {"Tool rental pickup queue": (initial, k, tuple(batches))}


class _Calendar:
    """One set of IDs per occupied appointment time, including closed orders."""

    def __init__(self, initial, k):
        self.scores = list(initial)
        self.k = k
        groups = defaultdict(set)
        for i, score in enumerate(initial):
            groups[score].add(i)
        self.groups = groups
        self.order = sorted(groups)
        self.answer = ()

    def apply(self, batch):
        answer = self.answer
        if answer and not batch:
            return answer
        scores, groups, order = self.scores, self.groups, self.order
        redraw = not answer
        if answer:
            last = answer[-1]
            cutoff = scores[last]

        for i, new in batch:
            old = scores[i]
            if old == new:
                continue
            if not redraw:
                best = old if old > new else new
                if best > cutoff or (best == cutoff and i <= last):
                    redraw = True

            source = groups[old]
            source.remove(i)
            if not source:
                del groups[old]
                order.pop(bisect_left(order, old))
            target = groups[new]
            if not target:
                insort(order, new)
            target.add(i)
            scores[i] = new

        if redraw:
            leading = []
            for score in reversed(order):
                leading.extend(sorted(groups[score]))
                if len(leading) >= self.k:
                    break
            self.answer = tuple(leading[:self.k])
        return self.answer


def special(initial, k):
    return _Calendar(initial, k)
