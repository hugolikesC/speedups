"""The latest published manuals in a document archive."""

from bisect import bisect_left, insort
from collections import defaultdict
from random import Random


def cases(seed):
    random = Random(seed).random

    def pick(n):
        return int(n * random())

    series = 96 + pick(53)
    per_series = 28
    k = (20, 25, 40, 50)[pick(4)]
    scores = []
    for _ in range(series):
        # Most manuals in a series share one edition date. Some received
        # a later individual amendment before the start of the week.
        days = 2 + pick(179)
        issue = -1440 * days + (480 if pick(2) else 1020)
        for _ in range(per_series):
            if pick(5) == 0:
                scores.append(-1440 * (1 + pick(days - 1)) + 540 + pick(480))
            else:
                scores.append(issue)
    initial = tuple(scores)
    batches = []

    def commit(changes):
        batches.append(tuple(changes))
        for doc, stamp in changes:
            scores[doc] = stamp

    def release(minute):
        # Each edited series becomes visible together. The following poll
        # can confirm a replayed notice or restore a withdrawn edition.
        available = list(range(series))
        changes = []
        for _ in range(1 + pick(4)):
            first = per_series * available.pop(pick(len(available)))
            stamp = minute - pick(6)
            for doc in range(first, first + per_series):
                if doc == first or pick(4):
                    changes.append((doc, stamp))
        review = []
        sample = changes.copy()
        for _ in range(min(pick(4), len(sample))):
            doc, stamp = sample.pop(pick(len(sample)))
            review.append((doc, scores[doc] if pick(3) == 0 else stamp))
        commit(changes)
        commit(review)

    for day in range(5):
        start = day * 1440
        release(start + 480)
        for minute in (600, 720, 840, 960):
            updates = {}
            for _ in range(pick(5) if minute != 720 else 0):
                updates[pick(len(scores))] = start + minute - pick(60)
            commit(tuple(updates.items()))
        release(start + 1020)
    return {"Latest editions in a manual archive": (initial, k, tuple(batches))}


class _Archive:
    def __init__(self, initial, k):
        self.scores = list(initial)
        self.k = k
        self._index()

    def _index(self):
        # Enumerating in ID order gives an already sorted list for each date.
        groups = defaultdict(list)
        for doc, stamp in enumerate(self.scores):
            groups[stamp].append(doc)
        self.groups = groups
        self.dates = sorted(groups)
        self.page = None

    def apply(self, batch):
        scores = self.scores
        if len(batch) * 4 >= len(scores):
            # Rebuild instead of repeatedly shifting long lists on bulk imports.
            for doc, stamp in batch:
                scores[doc] = stamp
            self._index()
        elif batch:
            groups, dates = self.groups, self.dates
            cutoff = scores[self.page[-1]] if self.page is not None else None
            for doc, stamp in batch:
                old = scores[doc]
                if old == stamp:
                    continue
                scores[doc] = stamp
                if cutoff is not None and (old >= cutoff or stamp >= cutoff):
                    self.page = None
                source = groups[old]
                source.pop(bisect_left(source, doc))
                if not source:
                    del groups[old]
                    dates.pop(bisect_left(dates, old))
                dest = groups.get(stamp)
                if dest is None:
                    insort(dates, stamp)
                    groups[stamp] = [doc]
                elif doc > dest[-1]:
                    dest.append(doc)
                else:
                    insort(dest, doc)

        if self.page is None:
            ids = []
            for stamp in reversed(self.dates):
                group = self.groups[stamp]
                need = self.k - len(ids)
                if len(group) >= need:
                    ids.extend(group[:need])
                    break
                ids.extend(group)
            self.page = tuple(ids)
        return self.page


def special(initial, k):
    return _Archive(initial, k)
