"""Online, bounded propagation of integer values and stable position ranks."""

from heapq import nlargest
from itertools import islice
from operator import itemgetter


def _splice(order, k, positions, ranked, high):
    """Fill the gap between high and low positions in ascending index order."""
    if not positions:
        return tuple(order[:k])
    if high >= k:
        return tuple(ranked[:k])
    answer = ranked[:high]
    left = 0
    for skip in positions:
        if left < skip:
            answer.extend(order[left:min(skip, left + k - len(answer))])
            if len(answer) == k:
                return tuple(answer)
        left = skip + 1
    answer.extend(order[left:left + k - len(answer)])
    if len(answer) < k:
        answer.extend(ranked[high:high + k - len(answer)])
    return tuple(answer)


def _patch(items, values, old, base, entering):
    """Repair a sparse position map without an inverse list for every key."""
    if len(entering) > 2:
        return None
    limit = len(items) // 32
    current = {}
    for pos in old:
        v = values[items[pos]]
        if v != base:
            current[pos] = v
    for key in entering:
        count = items.count(key)
        if count > limit - len(current):
            return None
        left = 0
        for _ in range(count):
            pos = items.index(key, left)
            current[pos] = values[key]
            left = pos + 1
    return current


class _Stream:
    def __init__(self, score, post, initial, k, capacity):
        self._score = score
        self._post = post
        self._fields = None if initial is None else initial.copy()
        self._k = k
        self._capacity = capacity
        self._users = {}
        self._values = {}
        self._posts = {}
        self._items = self._reply = None
        self._base = self._exceptions = self._order = self._shape = None
        self._key = None

    def _read(self, field):
        users = self._users.get(field)
        if users is None:
            self._users[field] = {self._key}
        else:
            users.add(self._key)
        return self._fields[field]

    def _sparse(self, n, base, exceptions):
        positions = sorted(exceptions)
        ranked = sorted(positions, key=exceptions.__getitem__, reverse=True)
        high = sum(v > base for v in exceptions.values())
        self._base, self._exceptions = base, exceptions
        # A new numeric scale may leave the entire ordering intact.
        shape = (n, high, ranked)
        if self._shape == shape:
            return self._reply
        self._shape = shape
        # An ordinary position after this prefix has at least k earlier
        # ordinary positions, even at the maximum permitted exception count.
        width = min(n, self._k + n // 32)
        if self._order is None or len(self._order) != width:
            self._order = tuple(range(width))
        return _splice(self._order, self._k, positions, ranked, high)

    def _rank(self, vector, keep):
        n, k = len(vector), self._k
        # Sampling nominates a value. The count, not the sample, decides.
        if n >= 32 and 8 * k >= n:
            base = vector[0] if vector[0] == vector[-1] else vector[n // 2]
            equal = vector.count(base)
            if keep and n - equal <= n // 32:
                if equal == n:
                    exceptions = {}
                else:
                    exceptions = {i: v for i, v in enumerate(vector) if v != base}
                return self._sparse(n, base, exceptions)
            if not keep and equal == n:
                self._base = self._exceptions = self._order = self._shape = None
                return tuple(range(k))
        self._base = self._exceptions = self._order = self._shape = None
        if k == 1:
            return (vector.index(max(vector)),)
        if 8 * k < n:
            return tuple(nlargest(k, range(n), key=vector.__getitem__))
        return tuple(sorted(range(n), key=vector.__getitem__, reverse=True)[:k])

    def apply(self, items, changes):
        fields, users = self._fields, self._users
        dirty = None
        for name, value in changes.items():
            if fields[name] != value:
                fields[name] = value
                bucket = users.pop(name, None)
                if bucket:
                    if dirty is None:
                        dirty = bucket
                    else:
                        dirty.update(bucket)

        same = items == self._items
        if same and not dirty:
            return self._reply

        cap = self._capacity
        keep = cap > 0 and len(items) <= cap
        old = self._values
        layout = old if same else dict.fromkeys(items)
        if same or layout.keys() == old.keys():
            active = retained = old
            work = dirty or ()
        else:
            active = layout
            retained = active if len(active) <= cap else dict.fromkeys(islice(active, cap))
            if users:
                dropped = old.keys() - retained.keys()
                if dropped:
                    for bucket in users.values():
                        bucket.difference_update(dropped)
            if dirty:
                for x in dirty:
                    old.pop(x, None)
            work = active

        posts = self._posts
        score, post = self._score, self._post
        watch = self._read
        plain_read = None if fields is None else fields.__getitem__
        entering = [] if same and self._exceptions is not None else None
        changed = False
        for x in work:
            previous = old.get(x)
            if active is not old and previous is not None:
                active[x] = previous
                continue
            if fields is None:
                raw = score(x)
            elif x in retained:
                self._key = x
                raw = score(x, watch)
            else:
                raw = score(x, plain_read)
            value = posts.get(raw)
            if value is None:
                value = posts[raw] = post(raw)
            if value != previous:
                active[x] = value
                changed = True
                if entering is not None and previous == self._base:
                    entering.append(x)

        self._key = None
        if len(posts) > cap:
            self._posts = {x: posts[x] for x in islice(reversed(posts), cap)}
        if retained is not active:
            for x in retained:
                retained[x] = active[x]
        self._values = retained
        if same and not changed:
            return self._reply
        if (not changed and active is old and self._exceptions is not None
                and not self._exceptions and len(items) == len(self._items)):
            # Every position still has the same value, even after reordering.
            self._items = items
            return self._reply

        if entering is not None:
            fixed = _patch(items, active, self._exceptions, self._base, entering)
            if fixed is not None:
                self._reply = self._sparse(len(items), self._base, fixed)
                return self._reply

        if len(items) > 1:
            vector = itemgetter(*items)(active)
        else:
            vector = tuple(map(active.__getitem__, items))
        result = vector if self._k is None else self._rank(vector, keep)
        self._items = items if keep else None
        self._reply = result if keep else None
        return result


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
