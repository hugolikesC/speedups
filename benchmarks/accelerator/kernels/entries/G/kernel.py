"""Bounded per-stage admission for pure integer batch calculations."""

from collections import Counter, defaultdict
from heapq import nlargest
from itertools import islice, repeat


class _Stage:
    """A ring of resident keys. The answer table may omit invalidated keys."""

    __slots__ = ("_fn", "_limit", "_live", "_credit", "_ring", "_hand", "_offset")

    def __init__(self, fn, limit):
        self._fn, self._limit = fn, limit
        self._live, self._credit = {}, {}
        self._ring = []
        self._hand = self._offset = 0

    def _discard(self, key):
        self._live.pop(key, None)

    def _compute(self, keys, prefix):
        return tuple(map(self._fn, keys))

    def _reward(self, keys):
        # Bound the bookkeeping when the frame fits. Rotate the sampled phase.
        if len(keys) == 1:
            self._credit[keys[0]] = 3
            return
        if len(keys) > 32:
            stride = (len(keys) + 31) // 32
            start = self._offset % stride
            keys = keys[start::stride]
            self._offset = (start + 1) % stride
        self._credit.update(dict.fromkeys(keys, 3))

    def _admit(self, bids):
        ring, credit, cap = self._ring, self._credit, self._limit
        remaining = len(ring)
        admitted = 0
        # A hand can visit each old slot at most once per frame. A new slot
        # is never evicted again before its value has been computed.
        for bid in (3, 2, 1, 0):
            candidates = bids[bid]
            if not candidates:
                continue
            if bid:
                cost, probes = 2, min(remaining, 3 * len(candidates))
            else:
                cost, probes = 1, min(remaining, len(candidates), max(1, cap // 16))
            for key in candidates:
                if len(ring) < cap:
                    ring.append(key)
                else:
                    while probes:
                        index = self._hand
                        self._hand = (index + 1) % cap
                        probes -= 1
                        remaining -= 1
                        old = ring[index]
                        balance = credit[old] - cost
                        if balance >= 0:
                            credit[old] = balance
                            continue
                        del credit[old]
                        self._discard(old)
                        ring[index] = key
                        break
                    else:
                        return admitted
                credit[key] = bid
                admitted += 1
        return admitted

    def _plan(self, items, row):
        # Save current hits before changing residency. A stronger contender
        # may evict a key whose answer is still needed by this very frame.
        counts = Counter(items) if len(row) != len(items) else None
        missing, bids = [], ([], [], [], [])
        live, credit = self._live, self._credit
        for key in row:
            copies = counts[key] if counts is not None else 1
            value = live.get(key)
            if value is None:
                missing.append(key)
            else:
                row[key] = value
            balance = credit.get(key)
            if balance is not None:
                # A stale entry saves only the duplicate evaluations.
                credit[key] = min(3, balance + copies - (value is None))
            else:
                group = bids[min(3, copies - 1)]
                if len(group) < self._limit:
                    group.append(key)
        self._admit(bids)
        return missing

    def _fit(self, items, row):
        # No histogram is needed if all new keys fit. Invalidated keys still
        # own slots, so even a full ring can accept a refresh in bulk.
        live, ring = self._live, self._ring
        if ring:
            missing = [key for key in row if key not in live]
            new = (missing if len(live) == len(ring)
                   else [key for key in missing if key not in self._credit])
            if len(ring) + len(new) > self._limit:
                return None
        else:
            new = missing = items if len(items) == len(row) else tuple(row)
        if new:
            ring.extend(new)
            self._credit.update(dict.fromkeys(new, 1))
        if len(missing) < len(row):
            self._reward(items)
        values = self._compute(missing, len(missing))
        live.update(zip(missing, values))
        return values if len(missing) == len(items) else tuple(map(live.__getitem__, items))

    def _disjoint(self, items):
        # Distinct, all new, and too many to fit. Only a prefix can win
        # since singleton bids tie and each replacement costs a probe.
        cap = self._limit
        bound = min(cap, cap - len(self._ring) + max(1, cap // 16))
        winners = self._admit((items[:bound], (), (), ()))
        values = self._compute(items, winners)
        if winners:
            self._live.update(zip(items[:winners], values))
        return values

    def _batch(self, items):
        if not items:
            return ()
        live, cap = self._live, self._limit
        if live:
            try:
                reply = tuple(map(live.__getitem__, items))
            except KeyError:
                pass
            else:
                self._reward(items)
                return reply

        row = dict.fromkeys(items)
        n, u = len(items), len(row)
        if not cap:
            if u == n:
                return self._compute(items, 0)
            values = self._compute(tuple(row), 0)
            row.update(zip(row, values))
            return tuple(map(row.__getitem__, items))

        # A sweep can save at most n-u duplicate calls plus one per resident
        # present. For sparse reuse, leave the entire ring undisturbed.
        if n >= 64 and n >= 4 * cap and n - u <= n // 16:
            overlap = len(self._credit.keys() & row.keys())
            if n - u + overlap <= n // 16:
                del row
                return self._compute(items, 0)

        if u == n and n + len(self._ring) > cap and self._credit.keys().isdisjoint(row):
            del row
            return self._disjoint(items)

        if u <= cap:
            reply = self._fit(items, row)
            if reply is not None:
                return reply

        missing = self._plan(items, row)
        values = self._compute(missing, None)
        for key, value in zip(missing, values):
            if key in self._credit:
                live[key] = value
            row[key] = value
        return values if len(missing) == n else tuple(map(row.__getitem__, items))


class _Pipeline(_Stage):
    """Source keys retain final answers. Post inputs have a separate ring."""

    __slots__ = ("_post", "_fields", "_k", "_reads", "_users")

    def __init__(self, score, post, initial, k, capacity):
        super().__init__(score, capacity)
        self._post = _Stage(post, capacity)
        self._fields = None if initial is None else initial.copy()
        self._k = k
        self._reads, self._users = {}, defaultdict(set)

    def _discard(self, key):
        self._live.pop(key, None)
        for name in self._reads.pop(key, ()):
            users = self._users[name]
            users.remove(key)
            if not users:
                del self._users[name]

    def _change(self, changes):
        dirty = set()
        for name, value in changes.items():
            if self._fields[name] != value:
                self._fields[name] = value
                dirty.update(self._users.get(name, ()))
        # Invalid keys retain a seat and credit, but no answer or read edges.
        for key in dirty:
            self._discard(key)

    def _compute(self, keys, prefix):
        # A known prefix owns all the winning slots. None denotes mixed bids.
        fields, score = self._fields, self._fn
        if fields is None:
            raw = tuple(map(score, keys))
        elif prefix == 0:
            raw = tuple(map(score, keys, repeat(fields.__getitem__)))
        else:
            # Only an admitted result needs a trace of its actual reads.
            def read(name):
                names.add(name)
                return fields[name]

            direct = fields.__getitem__
            raw = []
            pending = iter(keys)
            selected = islice(pending, prefix) if prefix is not None else pending
            for key in selected:
                if prefix is None and key not in self._credit:
                    raw.append(score(key, direct))
                    continue
                names = set()
                raw.append(score(key, read))
                if names:
                    self._reads[key] = names
                    for name in names:
                        self._users[name].add(key)
            if prefix is not None and prefix < len(keys):
                raw.extend(map(score, pending, repeat(direct)))
        return self._post._batch(raw)

    def apply(self, items, changes):
        if changes:
            self._change(changes)
        values = self._batch(items)
        k = self._k
        if k is None:
            return values
        if k == 1:
            return (values.index(max(values)),)
        positions = range(len(values))
        if 16 * k < len(values):
            return tuple(nlargest(k, positions, key=values.__getitem__))
        return tuple(sorted(positions, key=values.__getitem__, reverse=True)[:k])


def make(score, post, initial, k, capacity):
    """Return a fresh processor for an online stream of integer-key batches."""
    return _Pipeline(score, post, initial, k, capacity)
