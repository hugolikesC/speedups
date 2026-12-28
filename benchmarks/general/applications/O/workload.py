"""Rank projected transfer shortfalls at transit interchanges."""

from heapq import nlargest
from random import Random


def cases(seed):
    """One dispatch session, starting before regional revisions arrive."""
    draw = Random(seed).random

    def pick(stop):
        return int(draw() * stop)

    def forecast():
        # Half-minute ticks. A service may already be running late, or a
        # disruption may first become apparent in the regional revision.
        delay = pick(8)
        if pick(12) == 0:
            delay += 8 + pick(13)
        revised = max(0, delay + pick(7) - 3)
        if pick(25) == 0:
            revised += 6 + pick(8)
        return delay, revised

    initial = []
    regions = [[] for _ in range(4)]
    for hub in range(80):
        inbound = [forecast() for _ in range(4)]
        outbound = [forecast() for _ in range(5)]
        for arrival, new_arrival in inbound:
            for departure, new_departure in outbound:
                # Scheduled time available after allowing for the walk.
                slack = 2 + pick(19)
                score = 30 * (arrival - departure - slack)
                revised = 30 * (new_arrival - new_departure - slack)
                pos = len(initial)
                initial.append(score)
                if revised != score:
                    regions[hub // 20].append((pos, revised))

    batches = ((),) + tuple(tuple(changes) for changes in regions)
    return {"Tightest connections at transit interchanges": (tuple(initial), 3, batches)}


def _leaders(scores, width):
    """Select a fresh leading prefix, breaking ties by ascending position."""
    if width <= 8:
        # Compare raw scores in the heap. Recover just the requested IDs,
        # continuing past the last occurrence within each equal-score run.
        ids = []
        previous = None
        start = 0
        for value in nlargest(width, scores):
            if value != previous:
                start = 0
            pos = scores.index(value, start)
            ids.append(pos)
            start = pos + 1
            previous = value
        return ids

    ids = range(len(scores))
    if width * 4 < len(scores):
        return nlargest(width, ids, key=scores.__getitem__)
    return sorted(ids, key=scores.__getitem__, reverse=True)[:width]


class _Shortlist:
    """A certified prefix with up to three extra positions in reserve."""

    def __init__(self, initial, k):
        self.scores = list(initial)
        self.k = k
        self.width = min(len(initial), k + min(k, 3))
        self.head = []
        self.reply = None

    def apply(self, batch):
        head = self.head
        if head and not batch:
            return self.reply

        scores = self.scores
        n = len(scores)
        if not head or self.width * 4 >= n or len(batch) == n:
            for pos, value in batch:
                scores[pos] = value
            head = _leaders(scores, self.width)
        else:
            # Freeze the previous boundary before applying any replacements.
            last = head[-1]
            floor = scores[last]
            pool = set(head)
            for pos, value in batch:
                scores[pos] = value
                if value > floor or (value == floor and pos <= last):
                    pool.add(pos)

            # Only old leaders could have fallen through the boundary.
            for pos in head:
                value = scores[pos]
                if value < floor or (value == floor and pos > last):
                    pool.remove(pos)

            # Every excluded position now ranks behind every pool member.
            if self.k <= len(pool) <= n // 4:
                head = sorted(pool)
                head.sort(key=scores.__getitem__, reverse=True)
                del head[self.width:]
            else:
                head = _leaders(scores, self.width)

        self.head = head
        self.reply = tuple(head[:self.k])
        return self.reply


def special(initial, k):
    """Create an independent online dispatcher for these scores."""
    return _Shortlist(initial, k)
