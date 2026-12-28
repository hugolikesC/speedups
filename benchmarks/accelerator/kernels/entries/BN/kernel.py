"""A bounded online cache for composed maps and stable positional rank."""

from collections import defaultdict
from itertools import islice


def _unlink(users, keys):
    # Remove all the old edges together, including reads on untaken branches
    # when the next evaluation follows a different path.
    if users and keys:
        for readers in users.values():
            readers.difference_update(keys)


def _trim(cache, prior, used, cold, capacity, users=None):
    """Return missed residents, whether every new key stayed, and any eviction."""
    size = len(cache)
    if size <= capacity:
        return None, True, False

    # New entries have only been appended during this frame. Missing one
    # scan is harmless. Missing two in succession makes a resident replaceable.
    # Use only the old prefix. One-off misses need no second index.
    absent = set(islice(cache, prior))
    if absent:
        absent.difference_update(used)
    stale = absent.intersection(cold) if cold else ()
    evicted = False
    for key in stale:
        del cache[key]
        absent.remove(key)
        evicted = True
        if len(cache) == capacity:
            break

    admitted = len(cache) <= capacity
    if size > 2 * capacity:
        # Discard a large transient table's backing storage as well.
        keep = dict(islice(cache.items(), capacity))
        cache.clear()
        cache.update(keep)
        if users:
            retained = set(keep)
            for readers in users.values():
                readers.intersection_update(retained)
    elif users:
        if evicted:
            # Only keys actually removed from the old generation lose edges.
            stale.difference_update(absent)
            dropped = stale
        else:
            dropped = set()
        while len(cache) > capacity:
            dropped.add(cache.popitem()[0])
        _unlink(users, dropped)
    else:
        while len(cache) > capacity:
            cache.popitem()
    return absent.copy() if absent else None, admitted, evicted


class _Values(dict):
    """A hit is a direct dictionary lookup of the final integer."""

    def __init__(self, score, post, initial, capacity):
        super().__init__()
        self.score = score
        self.post = post
        self.fields = None if initial is None else initial.copy()
        self.capacity = capacity
        self.users = defaultdict(set) if initial is not None and capacity else None
        self.current = None
        self.posts = {}
        self.prior_posts = 0
        self.touched = set()
        self.post_cold = None

    def update_fields(self, changes):
        dirty = set()
        for field, value in changes.items():
            if self.fields[field] != value:
                self.fields[field] = value
                if self.users:
                    readers = self.users.get(field)
                    if readers:
                        dirty.update(readers)
        _unlink(self.users, dirty)
        return dirty

    def read(self, field):
        self.users[field].add(self.current)
        return self.fields[field]

    def __missing__(self, key):
        if self.fields is None:
            raw = self.score(key)
        elif self.capacity:
            self.current = key
            raw = self.score(key, self.read)
            self.current = None
        else:
            raw = self.score(key, self.fields.__getitem__)

        value = self.posts.get(raw)
        if value is None:
            value = self.posts[raw] = self.post(raw)
        elif self.prior_posts:
            self.touched.add(raw)
        self[key] = value
        return value

    def finish_posts(self):
        if self.touched or len(self.posts) != self.prior_posts:
            self.post_cold, _, _ = _trim(self.posts, self.prior_posts, self.touched,
                                          self.post_cold, self.capacity)
            self.prior_posts = len(self.posts)
            self.touched.clear()


def _period(items):
    """Check one candidate spacing. Any failed test falls back to the full input."""
    n = len(items)
    if n >= 64:
        try:
            step = items.index(items[0], 1, n // 2 + 1)
        except ValueError:
            return items
        if items[1] != items[step + 1] or items[-1] != items[-1 - step]:
            return items
        block = items[:step]
        copies, rest = divmod(n, step)
        if items == block * copies + block[:rest]:
            return block
    return items


def _rank(values, n, k):
    width = len(values)
    if k == 1:
        return (values.index(max(values)),)
    if n == width:
        return tuple(sorted(range(n), key=values.__getitem__, reverse=True)[:k])

    # Each score's positions appear in block order, then in offset order.
    offsets = defaultdict(list)
    for i, value in enumerate(values):
        offsets[value].append(i)
    result = []
    for value in sorted(offsets, reverse=True):
        group = offsets[value]
        for start in range(0, n, width):
            for i in group:
                if start + i >= n:
                    break
                result.append(start + i)
                if len(result) == k:
                    return tuple(result)


class _Stream:
    def __init__(self, score, post, initial, k, capacity):
        self._memo = _Values(score, post, initial, capacity)
        self._k = k
        self._cold = None
        self._forget()

    def _forget(self):
        self._order = self._members = self._values = self._answer = None
        self._floor = None

    def apply(self, items, changes):
        memo = self._memo
        k = self._k
        limit = memo.capacity
        dirty = memo.update_fields(changes) if changes else ()
        same = self._order == items
        if same:
            # A changed dependency need not change the composed answer.
            # Do not evaluate resident keys absent from this frame.
            self._cold = None
            if not dirty:
                return self._answer
            if self._members is None:
                self._members = set(items)
            rebuild = reorder = False
            for key in dirty:
                before = memo.pop(key)
                if key in self._members:
                    after = memo[key]
                    if after != before:
                        self._values = None
                        if k is None:
                            rebuild = True
                        elif before > self._floor and after > self._floor:
                            reorder = True
                        elif before >= self._floor or after >= self._floor:
                            rebuild = True
            if not rebuild:
                memo.finish_posts()
                if reorder:
                    # All strict winners stayed above the unchanged cutoff.
                    # Restore positional order before new ties are sorted.
                    winners = sorted(self._answer)
                    winners.sort(key=lambda i: memo[items[i]], reverse=True)
                    self._answer = tuple(winners)
                return self._answer

        # Even a different order or changed fields can produce the exact
        # same ordered vector. Save its rank witness until the comparison.
        previous_values = self._values
        previous_answer = self._answer
        if dirty and not same:
            for key in dirty:
                del memo[key]
            if self._members is None or not dirty.isdisjoint(self._members):
                self._forget()

        prior = len(memo)
        block = _period(items)
        values = tuple(map(memo.__getitem__, block))
        n = len(items)
        periodic = len(block) < n
        if k is None:
            if periodic:
                repeats, tail = divmod(n, len(block))
                values = values * repeats + values[:tail]
            answer = values
        elif not periodic and values == previous_values:
            answer = previous_answer
        else:
            answer = _rank(values, n, k)

        if not limit:
            memo.clear()
            memo.posts.clear()
            return answer

        memo.finish_posts()
        self._cold, admitted, evicted = _trim(memo, prior, block, self._cold,
                                                limit, memo.users)
        if n <= limit and admitted:
            self._order = items
            self._members = None
            self._answer = answer
            self._values = values if k is not None and not periodic else None
            self._floor = None if k is None else values[answer[-1] % len(values)]
        elif evicted:
            self._forget()
        return answer


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
