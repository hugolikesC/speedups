"""Rank archive volumes by the number of pages still awaiting a rescan."""

from bisect import bisect_left, insort
from collections import defaultdict
from random import Random


def cases(seed):
    draw = Random(seed).random

    def pick(stop):
        return int(draw() * stop)

    # A feeder problem can affect a run of pages in one bound catalogue.
    counts, follow_up = [], []
    for volume in range(3600):
        if pick(150) == 0:
            follow_up.append(volume)
            counts.append(12 + pick(34))
        else:
            counts.append(0 if pick(5) else 1 + pick(5))

    initial = tuple(counts)
    batches = [()]  # Opening the queue also requests a ranking.
    for _ in range(47):
        edits = []
        seen = set()
        for _ in range((0, 1, 1, 1, 2, 3)[pick(6)]):
            if follow_up and pick(2):
                volume = follow_up[pick(len(follow_up))]
            else:
                volume = pick(len(counts))
            while volume in seen:
                volume = pick(len(counts))
            seen.add(volume)

            pending = counts[volume]
            if pending and pick(4):
                revised = max(0, pending - 1 - pick(6))
            else:
                revised = pending + 1 + pick(4)
            counts[volume] = revised
            edits.append((volume, revised))
        batches.append(tuple(edits))
    return {"Archive volumes by pages awaiting rescan": (initial, 12, tuple(batches))}


class _Queue:
    __slots__ = ("scores", "limit", "groups", "levels", "cutoff", "reply")

    def __init__(self, initial, k):
        self.scores = list(initial)
        self.limit = k
        self.reply = None

    def _group(self):
        groups = defaultdict(list)
        for volume, score in enumerate(self.scores):
            if score:
                groups[score].append(volume)
        # Clean volumes are numerous. Keep zero in its proper order between
        # negative and positive scores, but build its ID list only if needed.
        groups[0] = None
        self.groups = groups
        self.levels = sorted(groups)

    def _leaders(self):
        result = []
        left = self.limit
        for score in reversed(self.levels):
            ids = self.groups[score]
            if ids is None:
                ids = [i for i, value in enumerate(self.scores) if value == 0]
                self.groups[score] = ids
            if len(ids) >= left:
                result.extend(ids[:left])
                self.cutoff = score
                self.reply = tuple(result)
                return self.reply
            result.extend(ids)
            left -= len(ids)
        raise ValueError("more leaders requested than available records")

    def apply(self, batch):
        scores = self.scores
        if self.reply is None or len(batch) * 4 >= len(scores):
            # Apply an initial or large batch before building any groups.
            for volume, value in batch:
                scores[volume] = value
            self._group()
            return self._leaders()
        if not batch:
            return self.reply

        cutoff, last = self.cutoff, self.reply[-1]
        groups, levels = self.groups, self.levels
        dirty = False
        for volume, value in batch:
            old = scores[volume]
            if old == value:
                continue
            # A change entirely below the old last place cannot affect the list.
            if (old > cutoff or value > cutoff
                    or (volume <= last and (old == cutoff or value == cutoff))):
                dirty = True

            prior = groups[old]
            if prior is not None:
                prior.pop(bisect_left(prior, volume))
                if not prior and old != 0:
                    del groups[old]
                    levels.pop(bisect_left(levels, old))

            if value not in groups:
                groups[value] = [volume]
                insort(levels, value)
            elif groups[value] is not None:
                insort(groups[value], volume)
            scores[volume] = value
        return self._leaders() if dirty else self.reply


def special(initial, k):
    """Create an independent live ranking. Only apply receives updates."""
    return _Queue(initial, k)
