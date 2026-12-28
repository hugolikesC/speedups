"""An online map and rank loop with exact slice reuse."""

from collections import OrderedDict
from heapq import nlargest
from itertools import groupby, islice


def _period(xs):
    # Bounded search. A missed period just takes the ordinary path.
    end = min(32, len(xs) // 2) + 1
    start = 1
    for _ in range(3):
        try:
            p = xs.index(xs[0], start, end)
        except ValueError:
            break
        if xs[1:6] == xs[p + 1:p + 6] and xs[-1] == xs[-1 - p]:
            if xs[p:] == xs[:-p]:
                return p
        start = p + 1
    return 0


def _slide(old, new):
    # One end of the shared interval must start at the beginning of a frame.
    # Probe a small forward shift, then a small backward shift.
    for left, right in ((old, new), (new, old)):
        try:
            i = left.index(right[0], 0, 65)
        except ValueError:
            continue
        m = min(len(left) - i, len(right))
        if (2 * m >= len(new) and left[i + m - 1] == right[m - 1]
                and left[i:i + 5] == right[:5] and left[i:i + m] == right[:m]):
            return (i, 0, m) if left is old else (0, i, m)
    return None


def _cycles(values, n, k):
    p = len(values)
    if k is None:
        q, tail = divmod(n, p)
        return values * q + values[:tail]
    if p == 1:
        return tuple(range(k))
    get = values.__getitem__
    order = sorted(range(p), key=get, reverse=True)
    if k == 1:
        return (order[0],)
    out = []
    for _, group in groupby(order, get):
        offsets = tuple(group)
        if len(offsets) == 1:
            first = offsets[0]
            out.extend(range(first, min(n, first + p * (k - len(out))), p))
            if len(out) == k:
                break
        else:
            for base in range(0, n, p):
                for offset in offsets:
                    pos = base + offset
                    if pos >= n:
                        break
                    out.append(pos)
                    if len(out) == k:
                        return tuple(out)
    return tuple(out)


def _rank(values, count):
    n = len(values)
    if count == 1:
        return (values.index(max(values)),)
    if 16 * count < n:
        return tuple(nlargest(count, range(n), key=values.__getitem__))
    return tuple(sorted(range(n), key=values.__getitem__, reverse=True)[:count])


def _reuse(table, xs, k, old_answer, slide):
    a, b, m = slide
    if k is None:
        get = table.__getitem__
        return (tuple(map(get, xs[:b])) + old_answer[a:a + m]
                + tuple(map(get, xs[b + m:])))

    # Keep only a provable prefix. Each discarded old candidate still
    # follows every surviving old winner after a uniform translation.
    winners = [i - a + b for i in old_answer if a <= i < a + m]
    limit = len(winners)
    if limit < k:
        return None
    if m == len(xs):
        return tuple(winners)
    candidates = list(range(b)) + winners
    candidates.extend(range(b + m, len(xs)))
    candidates.sort(key=lambda i: table[xs[i]], reverse=True)
    return tuple(candidates[:limit])


# Bucket values 2, 1, 0 mean seen this generation, previous, or neither.
_AGE = bytes((0, 0, 1)) + bytes(253)


class _Values(dict):
    """A hit returns the final integer through the built-in dict lookup."""

    def __init__(self, score, post, initial, capacity):
        self.score = score
        self.post = post
        self.fields = None if initial is None else initial.copy()
        self.users = {} if initial is None else {f: set() for f in initial}
        self.deps = {}
        self.trace = []
        self.current = None
        self.projected = {}
        self.capacity = capacity
        self.hot = OrderedDict()
        self.retained = set()
        self.marks = None
        self.remaining = 0

    def _read(self, field):
        group = self.users[field]
        if self.current not in group:
            group.add(self.current)
            self.trace.append(group)
        return self.fields[field]

    def __missing__(self, key):
        if self.fields is None:
            raw = self.score(key)
        else:
            self.current = key
            raw = self.score(key, self._read)
            self.current = None
            if self.trace:
                self.deps[key] = tuple(self.trace)
                self.trace.clear()
        answer = self.projected.get(raw)
        if answer is None:
            self.projected[raw] = answer = self.post(raw)
        self[key] = answer
        return answer

    def _clear_sources(self):
        self.clear()
        self.deps.clear()
        self.hot.clear()
        self.retained.clear()
        for group in self.users.values():
            group.clear()

    def _drop(self, key):
        del self[key]
        self.hot.pop(key, None)
        self.retained.discard(key)
        for group in self.deps.pop(key, ()):
            group.remove(key)

    def replace(self, changes):
        dirty = set()
        for name, value in changes.items():
            if self.fields[name] != value:
                self.fields[name] = value
                dirty.update(self.users[name])
        if not dirty:
            return False
        if len(dirty) == len(self):
            self._clear_sources()
        else:
            for key in dirty:
                self._drop(key)
        return True

    def _observe(self, recent):
        # Only sample on overflow. Aliases can change admission, never answers.
        c = self.capacity
        marks = self.marks
        if marks is None:
            marks = bytearray(64 * c + 257)
            self.remaining = 8 * c + 32
        hot = self.hot
        bound = (c + 1) // 2
        remaining = self.remaining
        size = len(marks)
        retained = self.retained
        for key in self:
            # Include admissions in short intervening frames. Exclude idle
            # residents, which could otherwise promote themselves forever.
            if key in retained and key not in recent:
                continue
            slot = hash(key) % size
            if marks[slot]:
                hot[key] = None
                hot.move_to_end(key)
                if len(hot) > bound:
                    hot.popitem(last=False)
            marks[slot] = 2
            remaining -= 1
            if not remaining:
                marks = marks.translate(_AGE)
                remaining = 8 * c + 32
        self.marks = marks
        self.remaining = remaining

    def trim(self, xs, old, slide):
        """Bound both tables. Return whether an ordered answer can be saved."""
        c = self.capacity
        if not c:
            self._clear_sources()
            self.projected.clear()
            return False
        if len(self.projected) > c:
            # Leave some slack between rebuilds of the projection cache.
            d = self.projected
            self.projected = {x: d[x] for x in islice(reversed(d), c - c // 8)}
            self.projected = dict(reversed(self.projected.items()))
        if len(self) <= c:
            return len(xs) <= c
        if slide and len(xs) <= c and len(self) <= c + 4:
            # At a tight capacity a one-place slide could otherwise rebuild
            # the whole cache. A departing position may have other copies.
            a, _, m = slide
            for key in old[:min(a, 4)] + old[a + m:a + m + 4]:
                if key in self and key not in xs:
                    self._drop(key)
                    if len(self) <= c:
                        return True

        recent = dict.fromkeys(xs)
        self._observe(recent)
        keep = set(self.hot)
        save = len(xs) <= c
        if len(recent) <= c and len(keep.union(recent)) <= c:
            keep.update(recent)
        elif slide and save:
            # A proven sliding window has priority over speculative reuse.
            keep = set(recent)
            self.hot = OrderedDict.fromkeys(x for x in self.hot if x in keep)
        else:
            save = False
        target = c - c // 8
        for key in reversed(self):
            if len(keep) >= target:
                break
            keep.add(key)
        saved = {x: y for x, y in self.items() if x in keep}
        self.clear()
        self.update(saved)
        self.retained = keep
        if self.deps:
            self.deps = {x: self.deps[x] for x in keep if x in self.deps}
            for group in self.users.values():
                if group:
                    group.intersection_update(keep)
        return save


class _Stream:
    def __init__(self, score, post, initial, k, capacity):
        self.values = _Values(score, post, initial, capacity)
        self.k = k
        self.previous = None
        self.answer = None

    def apply(self, items, changes):
        values = self.values
        k = self.k
        n = len(items)
        if changes and values.replace(changes):
            self.previous = self.answer = None
        if not n:
            return ()
        previous = self.previous
        if previous == items:
            return self.answer if k is None else self.answer[:k]

        answer = slide = None
        if (n >= 64 and previous is not None and len(previous) * 2 >= n
                and (k is None or 8 * k <= n)):
            slide = _slide(previous, items)
            if slide:
                answer = _reuse(values, items, k, self.answer, slide)
        if answer is None:
            p = _period(items) if n >= 32 else 0
            if p:
                first = tuple(map(values.__getitem__, items[:p]))
                answer = _cycles(first, n, k)
            else:
                answer = tuple(map(values.__getitem__, items))
                if k is not None:
                    extra = 0
                    if n <= values.capacity and n >= 64 and 1 < k <= n // 8:
                        extra = min(8, k)
                    answer = _rank(answer, k + extra)
        if values.trim(items, previous, slide):
            self.previous, self.answer = items, answer
        else:
            self.previous = self.answer = None
        return answer if k is None else answer[:k]


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
