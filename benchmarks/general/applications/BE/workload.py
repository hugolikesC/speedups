"""The most common topics in a live customer support backlog."""

from bisect import bisect_left, insort
from random import Random


_LABEL = 'Customer support topics by unresolved ticket count'


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    n = 2800 + pick(1201)
    k = 10 + pick(7)
    popular = 4 + pick(3)
    active = 180 + pick(91)
    ids = list(range(n))
    for j in range(active + 1):
        r = j + pick(n - j)
        ids[j], ids[r] = ids[r], ids[j]

    counts = [0] * n
    tickets = []
    for j in range(active):
        topic = ids[j]
        if j < popular:
            count = 32 + pick(33)
        elif j < popular + 16:
            count = 5 + pick(6)
        else:
            count = 1 + pick(2)
        counts[topic] = count
        tickets.extend([topic] * count)
    initial = tuple(counts)

    incident = ids[active]
    onset = 12 + pick(14)
    batches = []
    for window in range(43 + pick(11)):
        if window % 10 == 0:
            batches.append(())  # dashboard refresh between queue updates
        arrivals = 8 + pick(20)
        changes = {}

        # Resolve a sample of open tickets, keeping one topic ID per ticket.
        for _ in range(min(len(tickets), arrivals + pick(9) - 4)):
            j = pick(len(tickets))
            topic = tickets[j]
            tickets[j] = tickets[-1]
            tickets.pop()
            counts[topic] -= 1
            changes[topic] = counts[topic]

        for _ in range(arrivals):
            group = pick(10)
            if group < 4:
                topic = ids[pick(popular)]
            elif group < 6:
                topic = ids[popular + pick(16)]
            else:
                topic = pick(n)
            tickets.append(topic)
            counts[topic] += 1
            changes[topic] = counts[topic]

        # A product issue attracts reports, then a common resolution closes them.
        if onset <= window < onset + 4:
            reports = 9 + pick(13)
            tickets.extend([incident] * reports)
            counts[incident] += reports
            changes[incident] = counts[incident]
        elif window == onset + 9:
            tickets = [t for t in tickets if t != incident]
            counts[incident] = 0
            changes[incident] = 0

        # Dict insertion order preserves the first touch and the last count.
        batches.append(tuple(changes.items()))
    return {_LABEL: (initial, k, tuple(batches))}


class _Board:
    def __init__(self, initial, k):
        self.scores = list(initial)
        self.k = k
        self.keep = min(2 * k, len(initial))
        self._rebuild()

    def _rebuild(self):
        # Topics with multiple tickets outrank every score at or below one.
        keys = [(-s, i) for i, s in enumerate(self.scores) if s > 1]
        if len(keys) < self.keep:
            keys.extend((-s, i) for i, s in enumerate(self.scores) if s <= 1)
        keys.sort()
        self.ranked = keys[:self.keep]
        self.bound = self.ranked[-1]
        self.reply = tuple(i for _, i in self.ranked[:self.k])

    def apply(self, batch):
        scores = self.scores
        if len(batch) > len(scores) // 4:
            for i, value in batch:
                scores[i] = value
            self._rebuild()
            return self.reply

        ranked, bound = self.ranked, self.bound
        floor = -bound[0]
        changed = False
        for i, value in batch:
            old = scores[i]
            if old == value:
                continue
            scores[i] = value
            if old < floor and value < floor:
                continue
            previous = (-old, i)
            current = (-value, i)
            if previous <= bound:
                ranked.pop(bisect_left(ranked, previous))
                changed = True
            if current <= bound:
                insort(ranked, current)
                changed = True

        if len(ranked) < self.k:
            self._rebuild()
        elif changed:
            if len(ranked) > self.keep:
                del ranked[self.keep:]
                self.bound = ranked[-1]
            self.reply = tuple(i for _, i in ranked[:self.k])
        return self.reply


def special(initial, k):
    return _Board(initial, k)
