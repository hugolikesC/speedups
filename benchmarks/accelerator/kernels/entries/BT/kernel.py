"""Online maps and rankings with demand-built position and exception indexes."""

from collections import defaultdict
from heapq import nlargest
from itertools import islice


class _Sources(dict):
    """Cache final values by key and separately by intermediate score."""

    def __init__(self, score, post, fields, watch):
        self.score = score
        self.post = post
        self.fields = fields
        self.posted = {}
        self.readers = defaultdict(set)
        self.seen = set() if watch else None

    def _read(self, field):
        self.readers[field].add(self.key)
        return self.fields[field]

    def __missing__(self, key):
        if self.fields is None:
            raw = self.score(key)
        elif self.seen is None:
            raw = self.score(key, self.fields.__getitem__)
        else:
            self.seen.add(key)
            self.key = key
            raw = self.score(key, self._read)
            self.key = None
        final = self.posted.get(raw)
        if final is None:
            final = self.posted[raw] = self.post(raw)
        self[key] = final
        return final

    def replace(self, changes):
        dirty = set()
        for name, value in changes.items():
            if self.fields[name] != value:
                self.fields[name] = value
                dirty.update(self.readers.pop(name, ()))
        for key in dirty:
            self.pop(key, None)
        return dirty

    def trim(self, capacity, items):
        # Includes invalid keys still named in other fields' subscriptions.
        count = len(self) if self.seen is None else len(self.seen)
        overflow = count > capacity
        if overflow:
            keep = set(items[:capacity])
            current = {x: self[x] for x in keep}
            self.clear()
            self.update(current)
            if self.seen is not None:
                self.seen = keep
                for subscribers in self.readers.values():
                    subscribers.intersection_update(keep)
        if len(self.posted) > capacity:
            recent = tuple(islice(reversed(self.posted), capacity))
            self.posted = {x: self.posted[x] for x in reversed(recent)}
        return overflow


def _answer(values, k):
    if k is None:
        return tuple(values)
    n = len(values)
    if k == 1:
        return (values.index(max(values)),)
    if values.count(values[0]) == n:
        return tuple(range(k))
    if 12 * k < n:
        return tuple(nlargest(k, range(n), key=values.__getitem__))
    return tuple(sorted(range(n), key=values.__getitem__, reverse=True)[:k])


def _exceptions(values, k, ids, base, others):
    """Merge sorted exceptions with implicit runs of tied positions."""
    if not others:
        return ids[:k]
    gaps = sorted(others)
    top = [i for i in gaps if values[i] > base]
    top.sort(key=values.__getitem__, reverse=True)
    if len(top) >= k:
        return tuple(top[:k])
    left = 0
    for i in gaps:
        if i - left >= k - len(top):
            break
        top.extend(ids[left:i])
        left = i + 1
    top.extend(ids[left:left + k - len(top)])
    if len(top) < k:
        bottom = [i for i in gaps if values[i] < base]
        bottom.sort(key=values.__getitem__, reverse=True)
        top.extend(bottom[:k - len(top)])
    return tuple(top)


class _Frame:
    """Retain at most one order. A hot order can survive one interruption."""

    def __init__(self, items, values, answer):
        self.items = items
        self.values = values
        self.answer = answer
        self.pending = set()
        self.paused = False
        self.credit = 0
        self.positions = self.ids = None
        self.base = self.others = None
        self.crowded = False

    def _build(self, k):
        self.ids = tuple(range(len(self.items)))
        # One index per key suffices if the order contains no repeats.
        self.positions = dict(zip(self.items, self.ids))
        self.unique = len(self.positions) == len(self.items)
        if not self.unique:
            self.positions = defaultdict(list)
            for i, key in zip(self.ids, self.items):
                self.positions[key].append(i)
        self.values = list(self.values)
        if k is not None:
            self._try_base()

    def _try_base(self):
        v = self.values
        n = len(v)
        self.drift = 0
        sample = v[::n // 8]
        guess = max(sample, key=sample.count)
        if 8 * (n - v.count(guess)) <= n:
            self.base = guess
            self.others = {i for i, x in enumerate(v) if x != guess}
            self.crowded = False

    def refresh(self, source, k):
        self.paused = False
        dirty = self.pending
        n = len(self.items)
        if n >= 64 and 8 * len(dirty) <= n:
            self.credit = min(3, self.credit + 1)
        else:
            self.credit = max(0, self.credit - 2)
        if self.positions is None and self.credit == 3:
            self._build(k)
        elif self.positions is not None and not self.credit:
            self.positions = self.ids = self.base = self.others = None
            self.values = tuple(self.values)

        if self.positions is None:
            fresh = tuple(map(source.__getitem__, self.items))
            if fresh != self.values:
                self.values = fresh
                self.answer = _answer(fresh, k)
        else:
            self._patch(source, k)
        dirty.clear()
        return self.answer

    def _patch(self, source, k):
        values = self.values
        rerank = False
        if k is not None:
            border = self.answer[-1]
            floor = values[border]
        for key in self.pending:
            locs = self.positions.get(key)
            if locs is None:
                continue
            if self.unique:
                locs = (locs,)
            before = values[locs[0]]
            after = source[key]
            if before == after:
                continue
            if k is None:
                rerank = True
            elif not rerank:
                peak = max(before, after)
                rerank = peak > floor or (peak == floor and locs[0] <= border)
            for i in locs:
                values[i] = after
            if self.base is not None:
                if after == self.base:
                    self.others.difference_update(locs)
                else:
                    self.others.update(locs)
            elif k is not None and 4 * self.drift < len(values):
                self.drift += len(locs)
        if not rerank:
            return

        if k is not None and self.base is None and 4 * self.drift >= len(values):
            self._try_base()
        if self.base is not None:
            if 4 * len(self.others) <= len(values):
                self.crowded = False
                self.answer = _exceptions(values, k, self.ids, self.base, self.others)
                return
            if self.crowded:
                self.base = self.others = None
                self._try_base()
            else:
                self.crowded = True
        self.answer = _answer(values, k)


class _Stream:
    def __init__(self, score, post, initial, k, capacity):
        self.fields = None if initial is None else initial.copy()
        self.k = k
        self.capacity = capacity
        self.frame = None
        self.score, self.post = score, post
        if capacity:
            self.source = _Sources(score, post, self.fields, bool(self.fields))

    def apply(self, items, changes):
        cap, k = self.capacity, self.k
        if not cap:
            if changes:
                self.fields.update(changes)
            temp = _Sources(self.score, self.post, self.fields, False)
            return _answer(tuple(map(temp.__getitem__, items)), k)

        source, frame = self.source, self.frame
        if changes:
            invalid = source.replace(changes)
            if frame is not None:
                frame.pending.update(invalid)

        if frame is not None and items == frame.items:
            if not frame.pending:
                frame.paused = False
                return frame.answer
            answer = frame.refresh(source, k)
            source.trim(cap, items)
            return answer

        values = tuple(map(source.__getitem__, items))
        if k is not None and frame is not None and frame.positions is None and values == frame.values:
            answer = frame.answer
        else:
            answer = _answer(values, k)
        overflow = source.trim(cap, items)
        if not overflow and frame is not None and frame.positions is not None and not frame.paused:
            frame.paused = True
        elif len(items) <= cap:
            self.frame = _Frame(items, values, answer)
        else:
            self.frame = None
        return answer


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
