"""Online map and rank with independent admission for source and post values."""

from collections import defaultdict
from heapq import nlargest
from itertools import repeat


class _Gate:
    __slots__ = ("capacity", "live", "readers", "grants", "pilot", "credit", "rest")

    def __init__(self, capacity, watched=False):
        self.capacity = capacity
        self.live = {}
        self.readers = defaultdict(set) if watched else None
        self.grants = 0
        self.pilot = None
        self.credit = self.rest = 0

    def invalidate(self, fields, changes):
        # A former dependency can cause a harmless extra miss. Never drop a
        # live read edge until its entry is invalidated or evicted.
        if self.live:
            for name, value in changes.items():
                if fields[name] != value:
                    for key in self.readers.pop(name, ()):
                        self.live.pop(key, None)
            if not self.live:
                self.readers.clear()
                self.grants = 0
        fields.update(changes)

    def _bypass(self, sample):
        if self.capacity:
            if self.live:
                self.live.clear()
                if self.readers is not None:
                    self.readers.clear()
                self.grants = 0
            # Two cold surveys buy two calls with no survey at this stage.
            self.rest = 2 if self.pilot is not None else 0
            self.pilot = sample if len(sample) <= self.capacity else set()
            self.credit = 0

    def run(self, keys, compute):
        n = len(keys)
        live = self.live
        if live and self.credit == 4:
            # Only the dictionary probe is in the exception handler.
            try:
                return tuple(map(live.__getitem__, keys))
            except KeyError:
                pass

        # At most 24 positions, in short runs to see local repetition.
        if n <= 24:
            probe = keys
        else:
            mid = n // 2
            probe = keys[:8] + keys[mid - 4:mid + 4] + keys[-8:]
        sample = set(probe)
        duplicates = len(probe) - len(sample)
        hits = duplicates + (len(live.keys() & sample) if live else 0)
        # A previous pilot is evidence for admission only. It contains no answers.
        promote = False
        if self.pilot:
            common = len(self.pilot & sample)
            promote = (common * 3 >= len(sample) or
                       (common >= 2 and common * n * 2 >= len(sample) ** 2))
        if (not promote and hits * (3 + self.credit) < len(probe)
                and not (duplicates >= 2 and n > 2 * len(probe))):
            self._bypass(sample)
            return tuple(compute(keys, False))

        unique = sample if n == len(probe) else set(keys)
        missing = unique.difference(live) if live else unique
        saved = n - len(missing)
        retain = len(unique) <= self.capacity
        if not (promote and retain) and saved * (4 + self.credit) < n:
            self._bypass(sample)
            return tuple(compute(keys, False))

        self.pilot = None
        if self.capacity:
            self.credit = (4 * saved) // n
        if not missing:
            return tuple(map(live.__getitem__, keys))

        if retain:
            # Bound the number of distinct keys in old reverse edges as
            # well as the number of live answers. Reclaim on pressure only.
            if self.grants + len(missing) > self.capacity:
                kept = unique - missing
                live = self.live = {x: live[x] for x in kept}
                if self.readers is not None:
                    for seen in self.readers.values():
                        seen.intersection_update(kept)
                self.grants = len(kept)
            self.grants += len(missing)
            dest = live
        else:
            # The working set is too large. Keep new values local to the call.
            dest = {x: live[x] for x in unique - missing} if live else {}

        if not saved:
            # Distinct pilot promotion. Avoid gathering in the same order again.
            values = tuple(compute(keys, retain))
            dest.update(zip(keys, values))
            return values
        todo = tuple(missing)
        dest.update(zip(todo, compute(todo, retain)))
        return tuple(map(dest.__getitem__, keys))


class _Stream:
    __slots__ = ("_score", "_post", "_k", "_fields", "_read", "_source", "_tail",
                 "_ordered", "_answer")

    def __init__(self, score, post, initial, k, capacity):
        self._score, self._post, self._k = score, post, k
        self._fields = None if initial is None else dict(initial)
        self._read = None if initial is None else self._fields.__getitem__
        self._source = _Gate(capacity, initial is not None)
        self._tail = _Gate(capacity)
        self._ordered = self._answer = None

    def _observed(self, keys):
        fields, readers, score = self._fields, self._source.readers, self._score

        def read(name):
            readers[name].add(key)
            return fields[name]

        for key in keys:
            yield score(key, read)

    def _transform(self, values, retain):
        return map(self._post, values)

    def _pipeline(self, keys, retain):
        if self._read is None:
            raw = map(self._score, keys)
        elif retain:
            raw = self._observed(keys)
        else:
            raw = map(self._score, keys, repeat(self._read))
        if self._tail.rest:
            self._tail.rest -= 1
            return map(self._post, raw)
        return self._tail.run(tuple(raw), self._transform)

    def apply(self, items, changes):
        source = self._source
        if changes:
            before = len(source.live)
            source.invalidate(self._fields, changes)
            if len(source.live) != before:
                self._ordered = self._answer = None
        if not items:
            return ()
        if items == self._ordered:
            return self._answer
        self._ordered = self._answer = None
        if len(items) <= 4 and not source.live and not self._tail.live:
            # Two surveys can cost more than a handful of cheap calls.
            if self._read is None:
                raw = map(self._score, items)
            else:
                raw = map(self._score, items, repeat(self._read))
            scores = tuple(map(self._post, raw))
        elif source.rest:
            source.rest -= 1
            scores = tuple(self._pipeline(items, False))
        else:
            scores = source.run(items, self._pipeline)

        k = self._k
        if k is None:
            answer = scores
        elif k == 1:
            answer = (scores.index(max(scores)),)
        elif 16 * k < len(scores):
            answer = tuple(nlargest(k, range(len(scores)), key=scores.__getitem__))
        else:
            answer = tuple(sorted(range(len(scores)), key=scores.__getitem__, reverse=True)[:k])

        # A bypass empties the source table. If the frame fits, a nonempty
        # table therefore covers every position, including duplicate keys.
        if source.live and len(items) <= source.capacity:
            self._ordered, self._answer = items, answer
        return answer


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
