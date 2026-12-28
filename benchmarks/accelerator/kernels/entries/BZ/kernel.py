"""Adaptive mapping with separate protected and probationary cache entries."""

from collections import Counter, OrderedDict
from heapq import nlargest
from itertools import repeat


class _Bank:
    """One stage, with a bounded admission sample on direct frames."""

    def __init__(self, capacity):
        self.capacity = capacity
        self.protected_limit = (3 * capacity) // 4
        self.live = {}
        self.trial = OrderedDict()
        self.protected = OrderedDict()
        self.paths = {}
        self.users = {}
        self.credit = 0
        self.turn = 0

    def drop(self, key):
        del self.live[key]
        if key in self.protected:
            del self.protected[key]
        else:
            del self.trial[key]
        for name in self.paths.pop(key, ()):
            group = self.users[name]
            group.remove(key)
            if not group:
                del self.users[name]

    def confirm(self, key):
        if not self.protected_limit:
            return
        if key in self.protected:
            self.protected.move_to_end(key)
        else:
            del self.trial[key]
            self.protected[key] = None
            if len(self.protected) > self.protected_limit:
                old, _ = self.protected.popitem(last=False)
                self.trial[old] = None

    def plan(self, keys):
        """Return work, a gather index (or completed tuple), and promotions."""
        n = len(keys)
        if self.capacity:
            self.turn = (self.turn + 1) & 65535
        stride = (n + 31) // 32
        if stride == 1:
            sample = keys
        else:
            # A second phase avoids locking the entire sample to one lane
            # of an interleaved sequence (e.g. every other value).
            split = n // 2
            left = self.turn % stride
            right = (self.turn + 1 - split) % stride
            sample = keys[left:split:stride] + keys[split + right::stride]
        unique = set(sample)
        hits = self.live.keys() & unique if self.live else ()
        factor = 12 if self.credit >= 12 else 6
        for key in hits:
            # Prior reuse lowers the hurdle even in a mostly cold sweep.
            if key in self.protected:
                factor = 24
            self.confirm(key)
        possible = len(sample) - len(unique) + len(hits)
        consider = factor * possible >= len(sample)
        if not consider and stride > 1 and self.turn % 8 == 1:
            # Periodically catch repeats that the stride cannot see.
            consider = factor * (n - len(set(keys))) >= n
        if consider:
            if hits and len(hits) == len(unique):
                try:
                    result = tuple(map(self.live.__getitem__, keys))
                except KeyError:
                    pass
                else:
                    if self.capacity:
                        self.credit = (3 * self.credit + 64) // 4
                    return (), result, ()
            index = dict.fromkeys(keys)
            missing = []
            for key in index:
                value = self.live.get(key)
                if value is None:
                    missing.append(key)
                else:
                    index[key] = value
            saved = n - len(missing)
            if factor * saved >= n:
                if self.capacity:
                    self.credit = (3 * self.credit + (64 * saved // n)) // 4
                # A repeated key can establish reuse on its first frame.
                # Put such misses inside the contiguous admission window.
                hot = ()
                if self.protected_limit and len(unique) < len(sample):
                    room = self.capacity - len(self.protected)
                    frequent = Counter(sample).most_common()
                    hot = tuple(x for x, count in frequent
                                if count > 1 and x not in self.live)[:room]
                    if hot and len(missing) > room:
                        selected = set(hot)
                        missing = list(hot) + [x for x in missing if x not in selected]
                return missing, index, hot
        if self.capacity:
            self.credit = 3 * self.credit // 4
        return keys, None, ()

    def admission(self, size, memo, hot):
        if not self.capacity or not size:
            return 0, 0
        room = self.capacity - len(self.protected)
        if memo or size <= min(32, room):
            quota = min(size, room)
        else:
            quota = min(size, room, max(1, min(8, self.capacity // 8)))
        if quota == size or hot:
            return 0, quota
        start = ((self.turn - 1) * quota) % size
        return start, min(size, start + quota)

    def finish(self, keys, work, index, outputs, start, end, hot, traces=None):
        if index is None:
            result = outputs
        else:
            index.update(zip(work, outputs))
            result = tuple(map(index.__getitem__, keys))
        for i in range(start, end):
            key = work[i]
            if key in self.live:
                continue
            if len(self.live) == self.capacity:
                self.drop(next(iter(self.trial)))
            self.trial[key] = None
            self.live[key] = outputs[i]
            if traces is not None:
                names = traces[i - start]
                self.paths[key] = names
                for name in names:
                    if name in self.users:
                        self.users[name].add(key)
                    else:
                        self.users[name] = {key}
        for key in reversed(hot):
            self.confirm(key)
        return result


class _Stream:
    def __init__(self, score, post, initial, k, capacity):
        self.score = score
        self.post = post
        self.fields = None if initial is None else initial.copy()
        self.k = k
        self.source = _Bank(capacity)
        self.transform = _Bank(capacity)

    def _change(self, changes):
        discard = set()
        for name, value in changes.items():
            if self.fields[name] != value:
                self.fields[name] = value
                discard.update(self.source.users.get(name, ()))
        for key in discard:
            self.source.drop(key)

    def _scores(self, work, start, end):
        if self.fields is None:
            return tuple(map(self.score, work)), None
        lookup = self.fields.__getitem__
        if start == end:
            return tuple(map(self.score, work, repeat(lookup))), None

        # Instrument only the contiguous portion eligible for admission.
        seen = set()

        def read(name):
            seen.add(name)
            return lookup(name)

        traces = []
        raw = list(map(self.score, work[:start], repeat(lookup)))
        for key in work[start:end]:
            seen.clear()
            raw.append(self.score(key, read))
            traces.append(tuple(seen))
        raw.extend(map(self.score, work[end:], repeat(lookup)))
        return raw, traces

    def _post(self, raw):
        bank = self.transform
        work, index, hot = bank.plan(raw)
        if not work:
            return index
        start, end = bank.admission(len(work), index is not None, hot)
        outputs = tuple(map(self.post, work))
        return bank.finish(raw, work, index, outputs, start, end, hot)

    def apply(self, items, changes):
        if changes:
            self._change(changes)
        if not items:
            return ()
        bank = self.source
        work, index, hot = bank.plan(items)
        if work:
            start, end = bank.admission(len(work), index is not None, hot)
            raw, traces = self._scores(work, start, end)
            outputs = self._post(raw)
            values = bank.finish(items, work, index, outputs, start, end, hot, traces)
        else:
            values = index
        if self.k is None:
            return values
        positions = range(len(values))
        if self.k == 1:
            return (max(positions, key=values.__getitem__),)
        if self.k * 16 <= len(values):
            return tuple(nlargest(self.k, positions, key=values.__getitem__))
        return tuple(sorted(positions, key=values.__getitem__, reverse=True)[:self.k])


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
