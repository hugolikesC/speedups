"""Bounded batch map and stable top-k with bulk gathering."""

from collections import defaultdict
from heapq import nlargest
from itertools import islice, repeat
from operator import itemgetter


class _Posts(dict):
    def __init__(self, post):
        self.function = post

    def __missing__(self, raw):
        value = self[raw] = self.function(raw)
        return value

    def trim(self, capacity):
        if len(self) > capacity:
            # Leave space for new raws without a large copy on every miss.
            keep = dict(islice(self.items(), len(self) - (capacity + 1) // 2, None))
            self.clear()
            self.update(keep)


class _Sources(dict):
    """Values are final scores. A dictionary hit needs no Python callback."""

    def __init__(self, score, posts, initial):
        self.score = score
        self.posts = posts
        self.precise = initial is not None and bool(initial)
        self.fields = None if initial is None else initial.copy()
        self.lookup = None if initial is None else self.fields.__getitem__
        # One reverse set per field actually read. A stale edge can cause
        # an extra evaluation, never a false hit.
        readers = self.readers = defaultdict(set)
        current = self.current = [None]
        fields = self.fields
        self.retired = set()

        def read(name):
            readers[name].add(current[0])
            return fields[name]

        self.read = read

    def __missing__(self, key):
        if self.precise:
            self.current[0] = key
            raw = self.score(key, self.read)
            self.retired.discard(key)
        elif self.lookup is None:
            raw = self.score(key)
        else:
            raw = self.score(key, self.lookup)
        value = self[key] = self.posts[raw]
        return value

    def replace(self, changes):
        """Return true if a previously served answer might now differ."""
        fields = self.fields
        if changes.items() <= fields.items():
            return False
        broad = len(changes) >= 4 and 2 * len(changes) >= len(fields)
        if broad or not self.precise:
            # Treat wholesale replacements as one dependency on all fields.
            # A transition back to small edits pays one conservative reset.
            fields.update(changes)
            self.clear()
            self.readers.clear()
            self.retired.clear()
            self.precise = not broad
            return True

        before = len(self)
        for name, value in changes.items():
            if fields[name] == value:
                continue
            fields[name] = value
            affected = self.readers.pop(name, ())
            for key in affected:
                if self.pop(key, None) is not None:
                    self.retired.add(key)
        return len(self) != before

    def batch(self, keys):
        """Map a distinct, ordered batch that needs no per-read tracking."""
        if self.lookup is None:
            raw = map(self.score, keys)
        else:
            raw = map(self.score, keys, repeat(self.lookup))
        return map(self.posts.__getitem__, raw)

    def gather(self, items, capacity, stable):
        n = len(items)
        if not n:
            return ()
        if not self and not self.precise:
            keys = dict.fromkeys(items)
            mapped = self.batch(keys)
            if n == len(keys):
                values = tuple(mapped)
                if capacity:
                    self.update(zip(items, values))
                return values
            self.update(zip(keys, mapped))
        elif (n >= 32 and self and (not self.precise or stable) and len(self) <= 4 * n
              and items[0] not in self and items[n // 2] not in self
              and items[-1] not in self):
            # The probes only choose a loop. The exact difference determines
            # which keys to fill, including if all three probes were atypical.
            distinct = set(items)
            missing = tuple(distinct.difference(self))
            if self.precise and len(missing) >= 16 and 4 * len(missing) >= 3 * len(distinct):
                # The new items dominate and no fields changed. Downgrade
                # the whole table to one dependency on the field snapshot.
                self.precise = False
                self.readers.clear()
                self.retired.clear()
            if not self.precise:
                self.update(zip(missing, self.batch(missing)))

        if n == 1:
            values = (self[items[0]],)
        else:
            values = itemgetter(*items)(self)
        self.current[0] = None
        return values

    def trim(self, capacity, items, values):
        if len(self) + len(self.retired) <= capacity:
            return
        # A saved ordered frame must be fully represented in this table.
        # Overlong requests keep just their suffix, including any repeats.
        self.clear()
        self.retired.clear()
        self.update(zip(items[-capacity:], values[-capacity:]))
        if self.readers:
            live = set(self)
            for keys in self.readers.values():
                keys.intersection_update(live)


def _rank(values, k):
    if k == 1:
        return (values.index(max(values)),)
    n = len(values)
    if n >= 2048 and 32 * k <= n:
        return tuple(nlargest(k, range(n), key=values.__getitem__))
    return tuple(sorted(range(n), key=values.__getitem__, reverse=True)[:k])


class _Stream:
    def __init__(self, score, post, initial, k, capacity):
        self.k = k
        self.capacity = capacity
        self.posts = _Posts(post)
        self.sources = _Sources(score, self.posts, initial)
        if not capacity:
            self.sources.precise = False
        self.previous = self.values = self.answer = None

    def apply(self, items, changes):
        sources = self.sources
        capacity = self.capacity
        if not capacity:
            if changes:
                sources.fields.update(changes)
            values = sources.gather(items, 0, True)
            sources.clear()
            self.posts.clear()
            return values if self.k is None else _rank(values, self.k)

        invalidated = changes and sources.replace(changes)
        if not invalidated and items == self.previous:
            return self.answer
        values = sources.gather(items, capacity, not changes)
        if self.k is None:
            answer = values
        elif values == self.values:
            answer = self.answer
        else:
            answer = _rank(values, self.k)

        sources.trim(capacity, items, values)
        self.posts.trim(capacity)
        if len(items) <= capacity:
            self.previous, self.values, self.answer = items, values, answer
        else:
            self.previous = self.values = self.answer = None
        return answer


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
