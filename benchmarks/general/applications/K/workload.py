"""Live staging list for an equipment rental warehouse."""

from bisect import bisect_left, insort
from collections import defaultdict
from random import Random


def cases(seed):
    """Create the initial pick list scores and a series of desk revisions."""
    draw = Random(seed).random

    def pick(size):
        return int(draw() * size)

    # Time is measured in open half-hour slots. An earlier required start
    # ranks higher. A held reservation keeps its ID at the back of the list.
    lead = tuple(1 + pick(4) for _ in range(2400))
    initial = tuple(-1000 if pick(12) == 0 else prep - pick(160) for prep in lead)
    batches = [()]  # First display refresh before any edits arrive.
    for _ in range(47):
        updates = []
        seen = set()
        for _ in range(pick(4)):
            item = pick(len(lead))
            while item in seen:
                item = pick(len(lead))
            seen.add(item)
            action = pick(10)
            if action < 2:
                score = -1000
            elif action < 4:
                score = lead[item] - pick(4)  # Pickup moved to the first two hours.
            else:
                score = lead[item] - pick(160)
            updates.append((item, score))
        batches.append(tuple(updates))
    return {"Equipment rental staging list": (initial, 32, tuple(batches))}


class _Board:
    __slots__ = ("scores", "levels", "groups", "limit", "reply", "cutoff")

    def __init__(self, initial, k):
        self.scores = list(initial)
        self.limit = k
        self._index()

    def _index(self):
        groups = defaultdict(list)
        # Iterating in ID order establishes the tie order in every group.
        for item, score in enumerate(self.scores):
            groups[score].append(item)
        self.groups = groups
        self.levels = sorted(groups)
        self.reply = None
        self.cutoff = None

    def apply(self, batch):
        if not batch and self.reply is not None:
            return self.reply
        scores = self.scores
        if 2 * len(batch) >= len(scores):
            # For a broad revision, build each group once in ID order.
            for item, score in batch:
                scores[item] = score
            self._index()
            batch = ()
        groups = self.groups
        levels = self.levels
        cutoff = self.cutoff
        refresh = self.reply is None
        for item, new in batch:
            old = scores[item]
            if old == new:
                continue
            scores[item] = new
            source = groups[old]
            source.pop(bisect_left(source, item))
            if not source:
                del groups[old]
                levels.pop(bisect_left(levels, old))

            target = groups[new]
            if not target:
                insort(levels, new)
            insort(target, item)
            # Both scores below the old cutoff leave the display intact.
            # Refresh conservatively on a tie at the cutoff.
            if not refresh and (old >= cutoff or new >= cutoff):
                refresh = True

        if refresh:
            result = []
            remaining = self.limit
            for score in reversed(levels):
                items = groups[score]
                if len(items) >= remaining:
                    result.extend(items[:remaining])
                    self.cutoff = score
                    break
                result.extend(items)
                remaining -= len(items)
            self.reply = tuple(result)
        return self.reply


def special(initial, k):
    """Create an independent board that accepts one batch per apply call."""
    return _Board(initial, k)
