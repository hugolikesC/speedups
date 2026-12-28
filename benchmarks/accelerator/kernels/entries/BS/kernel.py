"""Online integer projection with verified tiles and translated exceptions."""

from itertools import islice
from operator import itemgetter


class _Values(dict):
    """Cached final values with a reverse index of all fields actually read."""

    def __init__(self, score, post, initial, capacity):
        super().__init__()
        self.score = score
        self.post = post
        self.posted = {}
        self.fields = None if initial is None else initial.copy()
        self.users = {f: set() for f in initial} if initial and capacity else {}
        self.active = None

    def _read(self, field):
        self.users[field].add(self.active)
        return self.fields[field]

    def __missing__(self, key):
        if self.fields is None:
            raw = self.score(key)
        elif self.users:
            self.active = key
            raw = self.score(key, self._read)
            self.active = None
        else:
            raw = self.score(key, self.fields.__getitem__)
        value = self.posted.get(raw)
        if value is None:
            value = self.posted[raw] = self.post(raw)
        self[key] = value
        return value

    def change(self, changes):
        dirty = set()
        for field, value in changes.items():
            if self.fields[field] != value:
                self.fields[field] = value
                if self.users:
                    dirty.update(self.users[field])
        if dirty:
            for key in dirty:
                del self[key]
            for readers in self.users.values():
                readers.difference_update(dirty)
        return dirty

    def trim(self, items, capacity):
        if not capacity:
            self.clear()
            self.posted.clear()
            return
        if len(self) > capacity:
            # A retained frame must have a live dependency record for every key.
            keep = set(items[-capacity:])
            fresh = {key: self[key] for key in keep}
            self.clear()
            self.update(fresh)
            for readers in self.users.values():
                readers.intersection_update(keep)
        if len(self.posted) > capacity:
            recent = islice(reversed(self.posted), capacity)
            self.posted = {v: self.posted[v] for v in recent}


def _gather(table, keys):
    if len(keys) > 1:
        return itemgetter(*keys)(table)
    if keys:
        return (table[keys[0]],)
    return ()


def _tile(keys):
    """A short, exactly verified repeating prefix, or the input itself."""
    n = len(keys)
    if n < 24:
        return keys
    limit = min(n // 2, 64)
    anchor = 0
    if keys[0] == keys[1]:
        if keys[0] == keys[-1] == keys[n // 2] and keys.count(keys[0]) == n:
            return keys[:1]
        # Prefer a change of key over multiple hits within the leading run.
        while anchor < limit and keys[anchor] == keys[0]:
            anchor += 1
        if anchor == limit:
            return keys
    start = anchor + 1
    for _ in range(3):
        try:
            hit = keys.index(keys[anchor], start, anchor + limit + 1)
        except ValueError:
            break
        p = hit - anchor
        if (keys[p] == keys[0] and keys[p + 1] == keys[1]
                and keys[-1] == keys[(n - 1) % p] and keys[p:] == keys[:-p]):
            return keys[:p]
        start = hit + 1
    return keys


def _match(left, right, need):
    """Seek a prefix of right inside left. Samples can only reject a match."""
    start = 0
    for _ in range(2):
        try:
            i = left.index(right[0], start, len(left) - need + 1)
        except ValueError:
            break
        size = min(len(left) - i, len(right))
        if (left[i + size - 1] == right[size - 1]
                and left[i + size // 2] == right[size // 2]
                and left[i:i + size] == right[:size]):
            return i, size
        start = i + 1
    return None


def _overlap(old, new):
    need = (3 * max(len(old), len(new)) + 3) // 4
    if min(len(old), len(new)) < max(32, need):
        return None
    hit = _match(old, new, need)
    if hit:
        return hit[0], 0, hit[1]
    hit = _match(new, old, need)
    if hit:
        return 0, hit[0], hit[1]
    return None


def _sparse(values):
    """Try one likely default. A poor guess falls back to stable sorting."""
    n = len(values)
    mid = n // 2
    common = values[mid]
    if n >= 3 and values[mid - 1] == values[mid + 1]:
        common = values[mid - 1]
    count = values.count(common)
    if count == n:
        return common, ()
    if n - count <= n // 32:
        return common, tuple((i, v) for i, v in enumerate(values) if v != common)
    return None


def _translate(summary, old_start, new_start, size, before, after):
    common, exceptions = summary
    shift = new_start - old_start
    out = [(i, v) for i, v in enumerate(before) if v != common]
    out.extend((i + shift, v) for i, v in exceptions
               if old_start <= i < old_start + size)
    out.extend((i, v) for i, v in enumerate(after, new_start + size) if v != common)
    if len(out) <= (new_start + size + len(after)) // 32:
        return common, tuple(out)
    return None


def _repair(table, keys, summary, dirty):
    """Patch a few invalid keys in a repeated frame, without a position index."""
    common, exceptions = summary
    out = [(i, v) for i, v in exceptions if keys[i] not in dirty]
    limit = len(keys) // 32
    for key in dirty:
        try:
            i = keys.index(key)
        except ValueError:
            continue
        value = table[key]
        if value != common:
            while True:
                if len(out) == limit:
                    return None
                out.append((i, value))
                try:
                    i = keys.index(key, i + 1)
                except ValueError:
                    break
    out.sort()
    return common, tuple(out)


def _sparse_rank(summary, n, k):
    common, exceptions = summary
    if not exceptions:
        return tuple(range(k))
    high = [pair for pair in exceptions if pair[1] > common]
    high.sort(key=itemgetter(1), reverse=True)
    answer = [i for i, _ in high[:k]]
    # Gaps between all exceptions give the tied positions in increasing order.
    end = min(k, len(high) + n - len(exceptions))
    start = 0
    for i, _ in exceptions:
        if len(answer) == end:
            break
        answer.extend(range(start, min(i, start + end - len(answer))))
        start = i + 1
    if len(answer) < end:
        answer.extend(range(start, start + end - len(answer)))
    if len(answer) < k:
        low = [pair for pair in exceptions if pair[1] < common]
        low.sort(key=itemgetter(1), reverse=True)
        answer.extend(i for i, _ in low[:k - len(answer)])
    return tuple(answer)


def _tile_rank(values, n, k):
    """Emit each equal-score band in cycle order, including any final fragment."""
    groups = {}
    for i, value in enumerate(values):
        groups.setdefault(value, []).append(i)
    if len(groups) == 1:
        return tuple(range(k))
    period = len(values)
    answer = []
    for value in sorted(groups, reverse=True):
        offsets = groups[value]
        if len(offsets) == 1:
            i = offsets[0]
            stop = min(n, i + period * (k - len(answer)))
            answer.extend(range(i, stop, period))
        else:
            for base in range(0, n, period):
                for i in offsets:
                    if base + i >= n:
                        break
                    answer.append(base + i)
                    if len(answer) == k:
                        return tuple(answer)
        if len(answer) == k:
            break
    return tuple(answer)


def _fresh(table, items, k):
    n = len(items)
    tile = _tile(items)
    values = _gather(table, tile)
    if k is None:
        if tile is items:
            return values, None
        copies, tail = divmod(n, len(tile))
        return values * copies + values[:tail], None
    if k == 1:
        return (values.index(max(values)),), None
    if tile is not items:
        return _tile_rank(values, n, k), None
    summary = _sparse(values)
    if summary is not None:
        return _sparse_rank(summary, n, k), summary
    order = sorted(range(n), key=values.__getitem__, reverse=True)
    return tuple(order[:k]), None


class _Stream:
    def __init__(self, score, post, initial, k, capacity):
        self.table = _Values(score, post, initial, capacity)
        self.k = k
        self.capacity = capacity
        self.last = None

    def apply(self, items, changes):
        table = self.table
        old = self.last
        dirty = table.change(changes) if changes else None
        if old and dirty and dirty.isdisjoint(old[0]):
            dirty = None
        if not items:
            if dirty:
                self.last = None
            return ()
        result = summary = None
        if old:
            keys, reply, profile = old
            if keys == items:
                if not dirty:
                    return reply
                if profile is not None and len(dirty) <= 3:
                    summary = _repair(table, keys, profile, dirty)
            elif not dirty and (self.k is None or profile is not None):
                match = _overlap(keys, items)
                if match:
                    a, b, length = match
                    left = _gather(table, items[:b])
                    right = _gather(table, items[b + length:])
                    if self.k is None:
                        result = left + reply[a:a + length] + right
                    else:
                        summary = _translate(profile, a, b, length, left, right)
            if summary is not None:
                if len(keys) == len(items) and summary == profile:
                    result = reply
                else:
                    result = _sparse_rank(summary, len(items), self.k)
        if result is None:
            result, summary = _fresh(table, items, self.k)
        table.trim(items, self.capacity)
        self.last = (items, result, summary) if len(items) <= self.capacity else None
        return result


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
