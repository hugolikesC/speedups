"""Online pure maps and stable position ranks with shared read sets."""

from collections import deque
from itertools import compress, islice, repeat
from operator import ne


def _recent(items, capacity):
    keep = set()
    for key in reversed(items):
        keep.add(key)
        if len(keep) == capacity:
            break
    return keep


class _Memo(dict):
    def __init__(self, run):
        self.run = run

    def __missing__(self, key):
        value = self.run(key)
        self[key] = value
        return value

    def trim(self, selected):
        keep = {key: self[key] for key in selected}
        self.clear()
        self.update(keep)


class _Watched(_Memo):
    def __init__(self, score, posts, fields, capacity):
        self.score = score
        self.posts = posts
        self.fields = fields
        self.direct = fields.__getitem__
        self.capacity = capacity
        self.pending = self.selected = None
        self.groups = {}
        self.index = {}
        self.trace = set()
        remember = self.trace.add

        def read(name):
            remember(name)
            return fields[name]

        self.read = read

    def _register(self, signature, keys):
        self.groups[signature] = keys
        for name in signature:
            bucket = self.index.get(name)
            if bucket is None:
                self.index[name] = {signature}
            else:
                bucket.add(signature)

    def __missing__(self, key):
        if self.pending is not None:
            # Only a miss on an oversized frame pays for a reverse scan.
            self.selected = _recent(self.pending, self.capacity)
            self.pending = None
        if self.selected is not None and key not in self.selected:
            # This key cannot survive the frame. No read trace is needed.
            value = self.posts[self.score(key, self.direct)]
            self[key] = value
            return value
        raw = self.score(key, self.read)
        signature = frozenset(self.trace)
        self.trace.clear()
        group = self.groups.get(signature)
        if group is None:
            self._register(signature, [key])
        else:
            group.append(key)
        value = self.posts[raw]
        self[key] = value
        return value

    def replace(self, changes):
        dead = set()
        groups = len(self.groups)
        for name, value in changes.items():
            if self.fields[name] != value:
                self.fields[name] = value
                if len(dead) < groups:
                    dead.update(self.index.get(name, ()))
        if not dead:
            return False

        if len(dead) == groups:
            self.clear()
            self.groups.clear()
            self.index.clear()
        else:
            remove = self.__delitem__
            for signature in dead:
                keys = self.groups.pop(signature)
                for name in signature:
                    bucket = self.index[name]
                    bucket.remove(signature)
                    if not bucket:
                        del self.index[name]
                # Drain in C. Every cached key belongs to exactly one group.
                deque(map(remove, keys), 0)
        return True

    def trim(self, selected):
        super().trim(selected)
        old = self.groups
        self.groups = {}
        self.index.clear()
        present = self.__contains__
        for signature, keys in old.items():
            live = list(filter(present, keys))
            if live:
                self._register(signature, live)


def _sparse(values, base, k):
    """Rank exceptional positions, filling ties with ascending index ranges."""
    n = len(values)
    mask = map(ne, values, repeat(base)) if base else values
    exceptions = list(compress(range(n), mask))
    result = [i for i in exceptions if values[i] > base]
    result.sort(key=values.__getitem__, reverse=True)
    if len(result) >= k:
        return tuple(result[:k])

    start = 0
    for stop in exceptions:
        end = start + k - len(result)
        if end <= stop:
            result.extend(range(start, end))
            return tuple(result)
        result.extend(range(start, stop))
        start = stop + 1
    result.extend(range(start, min(n, start + k - len(result))))
    if len(result) < k:
        lower = [i for i in exceptions if values[i] < base]
        lower.sort(key=values.__getitem__, reverse=True)
        result.extend(lower[:k - len(result)])
    return tuple(result)


def _rank(values, k):
    n = len(values)
    if k == 1:
        return (values.index(max(values)),)
    if n >= 64:
        first, mid, last = values[0], values[n // 2], values[-1]
        if first == mid or first == last or mid == last:
            base = mid if mid == last else first
            count = values.count(base)
            if count == n:
                return tuple(range(k))
            if n - count <= n // 16:
                return _sparse(values, base, k)

    order = list(range(n))
    order.sort(key=values.__getitem__, reverse=True)
    if k < n:
        del order[k:]
    return tuple(order)


class _Stream:
    def __init__(self, score, post, initial, k, capacity):
        self.k = k
        self.capacity = capacity
        self.fields = None if initial is None else initial.copy()
        posts = self.posts = _Memo(post)
        if initial is None:
            self.source = _Memo(lambda x: posts[score(x)])
        elif capacity:
            self.source = _Watched(score, posts, self.fields, capacity)
        else:
            read = self.fields.__getitem__
            self.source = _Memo(lambda x: posts[score(x, read)])
        self.last_items = self.last_values = self.last_answer = None

    def apply(self, items, changes):
        capacity = self.capacity
        source = self.source
        dirty = False
        if changes:
            if capacity:
                dirty = source.replace(changes)
            else:
                self.fields.update(changes)

        if not dirty and items == self.last_items:
            return self.last_answer

        oversized = self.fields is not None and 0 < capacity < len(items)
        if oversized:
            source.pending = items
        values = tuple(map(source.__getitem__, items))
        if oversized:
            if len(source) > capacity:
                source.trim(source.selected)
            source.pending = source.selected = None
        elif len(source) > capacity:
            if capacity:
                source.trim(_recent(items, capacity))
            else:
                source.clear()
        if self.k is None:
            answer = values
        elif values == self.last_values:
            answer = self.last_answer
        else:
            answer = _rank(values, self.k)

        posts = self.posts
        if not capacity:
            posts.clear()
        else:
            if len(posts) > capacity:
                # Keep recent insertions with space for the next batch.
                keys = list(islice(reversed(posts), (capacity + 1) // 2))
                keep = {key: posts[key] for key in reversed(keys)}
                posts.clear()
                posts.update(keep)

            if len(items) <= capacity:
                self.last_items = items
                self.last_values = values
                self.last_answer = answer
            else:
                self.last_items = self.last_values = self.last_answer = None
        return answer


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
