"""Online mapping and stable ranking with shared read-set invalidation."""

from heapq import heapify, heapreplace
from itertools import islice


def _rank(values, k):
    n = len(values)
    if k == 1:
        return (max(range(n), key=values.__getitem__),)
    if 8 * k >= n:
        return tuple(sorted(range(n), key=values.__getitem__, reverse=True)[:k])

    # Later positions never beat a tie with the worst winner so far.
    heap = [(values[i], -i) for i in range(k)]
    heapify(heap)
    cutoff = heap[0][0]
    for i in range(k, n):
        value = values[i]
        if value > cutoff:
            heapreplace(heap, (value, -i))
            cutoff = heap[0][0]
    heap.sort(reverse=True)
    return tuple(-neg for _, neg in heap)


class _Values(dict):
    """A plain integer at each hit. Only misses need dependency metadata."""

    def __init__(self, score, post, initial):
        super().__init__()
        self.score = score
        self.post = post
        self.posts = {}
        self.groups = {}
        self.users = {}
        self.recent = None
        self.members = None
        self.limit = 0

        if initial is None:
            self.fields = self.lookup = None
        else:
            fields = self.fields = initial.copy()
            self.lookup = fields.__getitem__
            seen = self.seen = set()

            def read(name):
                seen.add(name)
                return fields[name]

            self.read = read

    def __missing__(self, key):
        if self.lookup is None:
            raw = self.score(key)
        elif len(self) >= self.limit:
            # No retention possible or all slots for new keys are taken.
            raw = self.score(key, self.lookup)
        else:
            seen = self.seen
            raw = self.score(key, self.read)
            if seen != self.recent:
                sig = frozenset(seen)
                members = self.groups.get(sig)
                if members is None:
                    self.groups[sig] = members = set()
                    for name in sig:
                        self.users.setdefault(name, set()).add(sig)
                self.recent = sig
                self.members = members
            self.members.add(key)
            seen.clear()

        value = self.posts.get(raw)
        if value is None:
            self.posts[raw] = value = self.post(raw)
        self[key] = value
        return value

    def _unlink(self, sig):
        for name in sig:
            users = self.users[name]
            users.remove(sig)
            if not users:
                del self.users[name]
        return self.groups.pop(sig)

    def replace(self, changes):
        """Apply all replacements. Remove each affected group exactly once."""
        affected = set()
        fields = self.fields
        users = self.users
        for name, value in changes.items():
            if value != fields[name]:
                fields[name] = value
                if name in users:
                    affected.update(users[name])

        if not affected:
            return False
        if len(affected) == len(self.groups):
            self.clear()
            self.groups.clear()
            users.clear()
        else:
            for sig in affected:
                for key in self._unlink(sig):
                    del self[key]
        return True

    def finish(self, items, capacity):
        # The last-group shortcut is local to a single evaluation pass.
        self.recent = self.members = None
        if not capacity:
            self.clear()
            self.posts.clear()
            return
        if len(self) > capacity:
            # All of these keys were hits or among the first capacity misses.
            if len(items) <= capacity:
                keep = set(items)
            else:
                keep = set(islice(dict.fromkeys(items), capacity))
            saved = {key: self[key] for key in keep}
            self.clear()
            self.update(saved)
            for sig, members in tuple(self.groups.items()):
                members.intersection_update(keep)
                if not members:
                    self._unlink(sig)
        posts = self.posts
        if len(posts) > capacity:
            self.posts = dict(islice(posts.items(), len(posts) - capacity, None))


class _Stream:
    def __init__(self, score, post, initial, k, capacity):
        self._table = _Values(score, post, initial)
        self._capacity = capacity
        self._k = k
        self._items = self._values = self._answer = None

    def apply(self, items, changes):
        table = self._table
        invalidated = changes and table.replace(changes)
        if not invalidated and items == self._items:
            return self._answer

        capacity = self._capacity
        # An empty watched field set needs no dependency capture.
        table.limit = len(table) + capacity if table.fields else 0
        values = tuple(map(table.__getitem__, items))
        table.finish(items, capacity)

        if self._k is None:
            answer = values
        elif values == self._values:
            answer = self._answer
        else:
            answer = _rank(values, self._k)

        if capacity and len(items) <= capacity:
            self._items, self._values, self._answer = items, values, answer
        else:
            self._items = self._values = self._answer = None
        return answer


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
