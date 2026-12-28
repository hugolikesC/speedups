"""Online map and ranking with verified periods and watched source keys."""

from collections import defaultdict
from heapq import nlargest
from itertools import islice


def _expand(block, n):
    if len(block) == n:
        return block
    copies, extra = divmod(n, len(block))
    return block * copies + block[:extra]


def _period(items):
    """Try short periods. Only exact equality can justify compression."""
    n = len(items)
    if n < 16:
        return items
    stop = min(128, n)
    limit = stop // 2
    start = 1
    while start <= limit:
        try:
            p = items.index(items[0], start, limit + 1)
        except ValueError:
            break
        start = p + 1
        if items[limit] != items[limit - p] or items[stop - 1] != items[stop - p - 1]:
            continue
        if items[:stop - p] != items[p:stop]:
            continue
        block = items[:p]
        if stop == n or (items[-1] == items[-1 - p] and _expand(block, n) == items):
            return block
        break  # Do at most one full-size comparison.
    return items


def _rank(values, n, k):
    if k == 1:
        return (values.index(max(values)),)
    if n == len(values):
        # Different inputs can become periodic after the final projection.
        values = _period(values)
    width = len(values)
    if width == n:
        if 32 * k < n:
            return tuple(nlargest(k, range(n), key=values.__getitem__))
        return tuple(sorted(range(n), reverse=True, key=values.__getitem__)[:k])

    # Within a tie, interleave all equal phases in each cycle before moving
    # to the next cycle. A final partial cycle contributes only valid indices.
    phases = defaultdict(list)
    for offset, value in enumerate(values):
        phases[value].append(offset)
    if len(phases) == 1:
        return tuple(range(k))
    out = []
    for value in sorted(phases, reverse=True):
        offsets = phases[value]
        if len(offsets) == 1:
            first = offsets[0]
            end = min(n, first + width * (k - len(out)))
            out.extend(range(first, end, width))
            if len(out) == k:
                break
        else:
            for base in range(0, n, width):
                for offset in offsets:
                    place = base + offset
                    if place >= n:
                        break
                    out.append(place)
                    if len(out) == k:
                        return tuple(out)
    return tuple(out)


class _Memo(dict):
    """Source to projected value. Only misses execute user callbacks."""

    def __init__(self, score, post, initial):
        super().__init__()
        self.score = score
        self.post = post
        self.fields = None if initial is None else initial.copy()
        self.final = {}
        self.paths = {}
        self.users = defaultdict(set)
        self.trace = set()

    def _read(self, name):
        self.trace.add(name)
        return self.fields[name]

    def __missing__(self, key):
        if self.fields is None:
            raw = self.score(key)
        elif len(self) < self.track_until:
            raw = self.score(key, self._read)
            if self.trace:
                names = tuple(self.trace)
                self.trace.clear()
                self.paths[key] = names
                for name in names:
                    self.users[name].add(key)
        else:
            # A temporary miss too late to be retained across frames.
            raw = self.score(key, self.fields.__getitem__)
        value = self.final.get(raw)
        if value is None:
            value = self.post(raw)
            self.final[raw] = value
        self[key] = value
        return value

    def _detach(self, key):
        for name in self.paths.pop(key):
            readers = self.users[name]
            readers.remove(key)
            if not readers:
                del self.users[name]

    def change(self, changes):
        invalidated = False
        for name, value in changes.items():
            if self.fields[name] == value:
                continue
            self.fields[name] = value
            readers = self.users.get(name)
            if readers:
                invalidated = True
                if len(readers) == len(self.paths):
                    # A shared routing field invalidates every watched key.
                    # Tear down both indexes as units, retaining read-free keys.
                    if len(self) == len(readers):
                        self.clear()
                    else:
                        for key in readers:
                            del self[key]
                    self.users.clear()
                    self.paths.clear()
                    continue
                for key in tuple(readers):
                    self._detach(key)
                    del self[key]
        return invalidated

    def trim(self, block, capacity):
        if not capacity:
            self.clear()
            self.final.clear()
            return
        if len(self) > capacity:
            # Every retained miss was among the first capacity misses.
            chosen = islice(dict.fromkeys(block), capacity)
            keep = {key: self[key] for key in chosen}
            self.clear()
            self.update(keep)
            for key in tuple(self.paths):
                if key not in self:
                    self._detach(key)
        excess = len(self.final) - capacity
        if excess > 0:
            self.final = dict(islice(self.final.items(), excess, None))


class _Stream:
    def __init__(self, score, post, initial, k, capacity):
        self.memo = _Memo(score, post, initial)
        self.k = k
        self.capacity = capacity
        self.keys = self.values = self.last = None

    def apply(self, items, changes):
        memo = self.memo
        dirty = bool(changes) and memo.change(changes)
        n = len(items)
        same = self.last is not None and self.keys == items
        if same and not dirty:
            return self.last

        # Keep a full source tuple only when it fits. Its projected block
        # length also records the already verified period on a dirty replay.
        old = self.keys
        if old is not None and len(old) != len(self.values):
            old = old[:len(self.values)]
        block = old if same else _period(items)
        size = len(block)
        memo.track_until = len(memo) + self.capacity
        if not dirty and old == block:
            values = self.values
        elif (not dirty and old and 32 <= size < len(old)
              and old[0] == block[0] and old[:size] == block):
            values = self.values[:size]
        elif (not dirty and old and 32 <= len(old) < size
              and block[0] == old[0] and block[:len(old)] == old):
            values = self.values + tuple(map(memo.__getitem__, block[len(old):]))
        else:
            values = tuple(map(memo.__getitem__, block))

        if self.last is not None and len(self.keys) == n and self.values == values:
            answer = self.last
        elif self.k is None:
            answer = _expand(values, n)
        else:
            answer = _rank(values, n, self.k)

        memo.trim(block, self.capacity)
        if self.capacity and n <= self.capacity:
            self.keys, self.values, self.last = items, values, answer
        elif self.capacity and size <= self.capacity:
            self.keys, self.values, self.last = block, values, None
        else:
            self.keys = self.values = self.last = None
        return answer


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
