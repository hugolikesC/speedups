"""Exact batch reuse and top-k repair across ordered integer frames."""

from collections import defaultdict
from functools import lru_cache


class _Values(dict):
    """Current source key -> final value, plus exact watched read sets."""

    def __init__(self, score, post, initial, capacity):
        self.score = score
        self.fields = None if initial is None else initial.copy()
        self.capacity = capacity
        self.reads = {}
        self.users = defaultdict(set)
        if capacity:
            # Keep the bound representable even for arbitrary-size capacities.
            @lru_cache(maxsize=min(capacity, 1 << 30))
            def project(raw):
                return post(raw)

            self.project = project
        else:
            self.project = post

    def _record(self, x, names):
        self.reads[x] = names
        for name in names:
            self.users[name].add(x)

    def __missing__(self, x):
        fields = self.fields
        if fields is None:
            raw = self.score(x)
        elif not self.capacity:
            raw = self.score(x, fields.__getitem__)
        else:
            names = set()

            def read(name):
                names.add(name)
                return fields[name]

            raw = self.score(x, read)
            if names:
                self._record(x, tuple(names))
        final = self.project(raw)
        self[x] = final
        return final

    def _drop(self, x):
        del self[x]
        for name in self.reads.pop(x, ()):
            keys = self.users[name]
            keys.remove(x)
            if not keys:
                del self.users[name]

    def replace(self, changes):
        dirty = set()
        for name, value in changes.items():
            if self.fields[name] != value:
                self.fields[name] = value
                dirty.update(self.users.get(name, ()))
        for x in dirty:
            self._drop(x)
        return dirty

    def trim(self, items):
        cap = self.capacity
        if not cap:
            self.clear()
        elif len(self) > cap:
            if len(items) <= cap:
                # All positions in a retained frame must have a valid entry.
                for x in self.keys() - items:
                    self._drop(x)
            else:
                # Release oversized scratch tables along with their entries.
                keep = {x: self[x] for x in items[:cap]}
                reads = self.reads
                self.clear()
                self.update(keep)
                self.reads = {}
                self.users.clear()
                if reads:
                    for x in keep:
                        if x in reads:
                            self._record(x, reads[x])


def _dirty_span(items, dirty):
    """Cover every occurrence of a few invalidated keys on an unchanged frame."""
    if len(dirty) > 3 or len(items) < 96:
        return None
    lo, hi = len(items), 0
    for x in dirty:
        start = 0
        for _ in range(9):
            try:
                i = items.index(x, start)
            except ValueError:
                break
            lo = min(lo, i)
            start = i + 1
            hi = max(hi, start)
        else:
            return None
    if not hi:
        return 0, 0, 0
    if 2 * (hi - lo) <= len(items):
        return lo, hi, hi
    return None


def _layout(a, b):
    """An exact left rotation, a replaced middle (lo, old_end, new_end), or None."""
    m, n = len(a), len(b)
    size = min(m, n)
    if size < 96 or max(m, n) > 2 * size:
        return None
    if a[0] != b[0] and a[-1] != b[-1]:
        if m == n:
            start = 1
            for _ in range(3):
                try:
                    cut = a.index(b[0], start)
                except ValueError:
                    break
                if (a[cut - 1] == b[-1] and a[cut:] == b[:n - cut]
                        and a[:cut] == b[n - cut:]):
                    return cut
                start = cut + 1
        return None

    lo, stop, end = 0, m, n
    for width in (256, 32, 4, 1):
        limit = min(stop, end)
        while lo + width <= limit and a[lo:lo + width] == b[lo:lo + width]:
            lo += width
        while lo + width <= limit and a[stop - width:stop] == b[end - width:end]:
            stop -= width
            end -= width
            limit -= width
    if 2 * (lo + n - end) >= size:
        return lo, stop, end
    return None


def _period(items):
    """Bound the number of proposals, verify every accepted period in full."""
    first = items[0]
    start = 1
    for _ in range(3):
        try:
            p = items.index(first, start, 33)
        except ValueError:
            break
        if (items[-1] == items[-1 - p] and items[1:5] == items[p + 1:p + 5]
                and items[p:] == items[:-p]):
            return p
        start = p + 1
    return 0


def _period_order(motif, n, count):
    groups = {}
    for offset, value in enumerate(motif):
        groups.setdefault(value, []).append(offset)
    if len(groups) == 1:
        return range(count)
    order = []
    for value in sorted(groups, reverse=True):
        offsets = groups[value]
        for base in range(0, n, len(motif)):
            for offset in offsets:
                i = base + offset
                if i >= n:
                    break
                order.append(i)
                if len(order) == count:
                    return order
    return order


def _repair(shape, proof, n, goal, value):
    """Translate the bound and the complete set of (score, -index) pairs above it."""
    (t, negative), leaders = proof
    first = -negative  # An unlisted tie with score t must be at or after first.
    if type(shape) is int:
        # No possible hidden ties if first == n. Otherwise the cut can expose one.
        if first < n:
            first = max(0, first - shape)
        pool = [(s, -((-j - shape) % n)) for s, j in leaders]
    else:
        lo, stop, end = shape
        delta = end - stop
        # An unknown suffix starts after both the cutoff and the replaced slice.
        if first >= lo:
            first = max(first, stop) + delta
        pool = [(s, j if -j < lo else j - delta)
                for s, j in leaders if -j < lo or -j >= stop]
        for i in range(lo, end):
            s = value(i)
            if s >= t:
                pool.append((s, -i))

    upper = (t, -first)
    known = sorted((pair for pair in pool if pair > upper), reverse=True)
    if len(known) > goal:
        upper = known[goal]
        del known[goal:]
    return upper, tuple(known)


def _refill(v, proof, k, goal):
    """Recover exposed ties in index order. Fall back if a lower score is needed."""
    (t, negative), leaders = proof
    known = list(leaders)
    first = -negative
    while len(known) < goal and first < len(v):
        try:
            i = v.index(t, first)
        except ValueError:
            first = len(v)
            break
        known.append((t, -i))
        first = i + 1
    if len(known) < k:
        return None
    return (t, -first), tuple(known)


def _positions(proof, k):
    return tuple(-j for _, j in proof[1][:k])


def _select(v, k, save, goal, motif):
    proof = None
    if motif is not None:
        order = _period_order(motif, len(v), goal + 1 if save else k)
    elif k == 1:
        best = max(v)
        i = v.index(best)
        if save:
            proof = (best, -i - 1), ((best, -i),)
        return (i,), proof
    else:
        order = sorted(range(len(v)), key=v.__getitem__, reverse=True)
    if save:
        first = order[goal]
        proof = (v[first], -first), tuple((v[i], -i) for i in order[:goal])
    return tuple(order[:k]), proof


def _expand(get, items, old, shape):
    if shape is not None and old[1] is not None:
        v = old[1]
        if type(shape) is int:
            return v[shape:] + v[:shape], None
        lo, stop, end = shape
        return v[:lo] + tuple(map(get, items[lo:end])) + v[stop:], None
    n = len(items)
    p = _period(items) if n >= 96 else 0
    if p:
        motif = tuple(map(get, items[:p]))
        return motif * (n // p) + motif[:n % p], motif
    return tuple(map(get, items)), None


def _evaluate(get, items, k, retain, old, shape):
    if k is None:
        v, _ = _expand(get, items, old, shape)
        return v, v, None

    n = len(items)
    goal = max(16, 2 * k)
    proof = None
    if shape is not None and old[3] is not None:
        proof = _repair(shape, old[3], n, goal, lambda i: get(items[i]))
        if len(proof[1]) >= k:
            # No dense vector of current scores was constructed.
            return None, _positions(proof, k), proof

    v, motif = _expand(get, items, old, shape)
    if old is not None and old[1] is not None:
        if old[1] == v:
            return v, old[2], old[3]
        if shape is None and old[3] is not None:
            match = _layout(old[1], v)
            if match is not None:
                proof = _repair(match, old[3], n, goal, v.__getitem__)
    if proof is not None:
        if len(proof[1]) < k:
            proof = _refill(v, proof, k, goal)
        if proof is not None:
            return v, _positions(proof, k), proof
    save = retain and n >= 96 and 4 * k <= n
    answer, proof = _select(v, k, save, goal, motif)
    return v, answer, proof


class _Stream:
    def __init__(self, score, post, initial, k, capacity):
        self.values = _Values(score, post, initial, capacity)
        self.k = k
        self.previous = None

    def apply(self, items, changes):
        memo = self.values
        dirty = changes and memo.replace(changes)
        old = self.previous
        n = len(items)
        if not n:
            self.previous = None
            return ()

        shape = None
        if old is not None:
            if old[0] == items:
                if not dirty:
                    return old[2]
                shape = _dirty_span(items, dirty)
            elif not dirty:
                shape = _layout(old[0], items)

        retain = n <= memo.capacity
        v, answer, proof = _evaluate(memo.__getitem__, items, self.k, retain, old, shape)
        memo.trim(items)
        self.previous = (items, v, answer, proof) if retain else None
        return answer


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
