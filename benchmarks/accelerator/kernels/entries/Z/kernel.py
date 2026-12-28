"""Online map and stable top-k with a bounded, certified ranking prefix."""

from bisect import bisect_left, bisect_right, insort
from collections import OrderedDict, defaultdict
from heapq import nlargest
from itertools import islice
from operator import itemgetter


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)


class _Stream:
    def __init__(self, score, post, initial, k, capacity):
        self._score = score
        self._post = post
        self._fields = None if initial is None else initial.copy()
        self._k = k
        self._capacity = capacity
        self._values = OrderedDict()  # source key -> final projected integer
        self._reads = {}
        self._users = defaultdict(set)
        self._memo = {}               # raw score -> final projected integer
        self._items = self._groups = self._answer = self._prefix = None
        self._width = 0

    def _project(self, raw):
        value = self._memo.get(raw)
        if value is None:
            value = self._memo[raw] = self._post(raw)
        return value

    def _evaluate(self, key):
        fields = self._fields
        if fields is None:
            raw = self._score(key)
        else:
            names = set()

            def read(name):
                names.add(name)
                return fields[name]

            raw = self._score(key, read)
            # Keep an unchanged read set in place across raw score edits.
            # A branch switch must rewire it even for an equal projection.
            prior = self._reads.get(key)
            if prior != names:
                if prior:
                    for name in prior:
                        self._users[name].remove(key)
                self._reads[key] = names
                for name in names:
                    self._users[name].add(key)
        value = self._values[key] = self._project(raw)
        return value

    def _remove(self, key):
        if self._fields is not None:
            for name in self._reads.pop(key):
                self._users[name].remove(key)
        del self._values[key]

    def _load(self, groups):
        """Produce a lookup for this frame, protecting current keys on eviction."""
        cache = self._values
        cap = self._capacity
        if len(groups) <= cap:
            for key in groups:
                if key not in cache:
                    self._evaluate(key)
            while len(cache) > cap:
                key = next(iter(cache))
                if key in groups:
                    cache.move_to_end(key)
                else:
                    self._remove(key)
            return cache

        # Oversized working set. Retain the first cap distinct keys. Use
        # all valid old hits before eviction, even hits outside that prefix.
        for key in islice(groups, cap):
            if key in cache:
                cache.move_to_end(key)
            else:
                self._evaluate(key)
        fields = self._fields
        read = None if fields is None else fields.__getitem__
        score = self._score
        for key in groups:
            value = cache.get(key)
            if value is None:
                raw = score(key) if read is None else score(key, read)
                value = self._project(raw)
            groups[key] = value
        while len(cache) > cap:
            self._remove(next(iter(cache)))
        return groups

    def _render(self, items, values):
        """Fresh map or stable selection. Decorate only the retained prefix."""
        mapped = map(values.__getitem__, items)
        k = self._k
        if k is None:
            return tuple(mapped)
        scores = list(mapped)
        n = len(items)
        maintain = self._items is not None and bool(self._fields) and n >= 2 * k + 8
        width = k + min(32, max(4, k // 2)) if maintain else k
        order = scores.__getitem__
        if width == 1:
            return (max(range(n), key=order),)
        if width * 64 < n:
            best = nlargest(width, range(n), key=order)
        else:
            best = sorted(range(n), key=order, reverse=True)[:width]
        if maintain:
            self._width = width
            self._prefix = [(-scores[i], i) for i in best]
        return tuple(best[:k])

    def _repair(self, old):
        """Try to certify k positions using the previous prefix and changed keys."""
        prefix = self._prefix
        boundary = prefix[-1]
        floor = -boundary[0]
        values = self._values
        possible = [x for x in old if old[x] >= floor or values[x] >= floor]
        if not possible:
            return True
        groups = self._groups
        width = self._width
        if len(possible) > max(4, len(groups) // 4):
            return False

        # Many layouts never reach a visible edit near the cutoff. Delay
        # allocating the occurrence lists until a repair could need them.
        key = possible[0]
        if groups[key] is None:
            for x in groups:
                groups[x] = []
            for i, x in enumerate(self._items):
                groups[x].append(i)

        k = self._k
        if len(possible) == 1 and len(groups[key]) == 1:
            i = groups[key][0]
            before = (-old[key], i)
            after = (-values[key], i)
            if before > boundary and after > boundary:
                return True
            winner = prefix[k - 1]
            if before <= boundary:
                prefix.pop(bisect_left(prefix, before))
            if after <= boundary:
                insort(prefix, after)
                if len(prefix) > width:
                    prefix.pop()
            if len(prefix) < k:
                return False
            if before <= winner or after <= winner:
                self._answer = tuple(map(itemgetter(1), prefix[:k]))
            return True

        # For a tied score, only positions through the old boundary qualify.
        # Even an enormous duplicate group needs at most width candidates.
        entrants = []
        remove = False
        limit = min(2 * width, max(8, len(self._items) // 4))
        for x in possible:
            ids = groups[x]
            if old[x] > floor or (old[x] == floor and ids[0] <= boundary[1]):
                remove = True
            value = values[x]
            if value < floor:
                continue
            count = min(width, len(ids))
            if value == floor:
                count = bisect_right(ids, boundary[1], 0, count)
            if len(entrants) + count > limit:
                return False
            neg = -value
            entrants.extend((neg, i) for i in ids[:count])

        if remove:
            items = self._items
            prefix = [pair for pair in prefix if items[pair[1]] not in old]
        elif not entrants:
            return True
        if len(prefix) + len(entrants) < k:
            return False
        prefix.extend(entrants)
        prefix.sort()
        del prefix[width:]
        self._prefix = prefix
        self._answer = tuple(map(itemgetter(1), prefix[:k]))
        return True

    def apply(self, items, changes):
        same = items is self._items or items == self._items
        if same and not changes:
            return self._answer

        dirty = set()
        if changes:
            fields = self._fields
            for name, value in changes.items():
                if fields[name] != value:
                    fields[name] = value
                    dirty.update(self._users.get(name, ()))

        if same:
            if not dirty:
                return self._answer
            old = {}
            for key in dirty:
                if key not in self._groups:
                    self._remove(key)
                    continue
                prior = self._values[key]
                if self._evaluate(key) != prior:
                    old[key] = prior
            if old and (self._prefix is None or not self._repair(old)):
                self._answer = self._render(items, self._values)
            answer = self._answer
        else:
            for key in dirty:
                self._remove(key)
            self._items = self._groups = self._answer = self._prefix = None
            groups = dict.fromkeys(items)
            values = self._load(groups)
            retain = 0 < self._capacity and len(items) <= self._capacity
            if retain:
                self._items, self._groups = items, groups
            answer = self._render(items, values)
            if retain:
                self._answer = answer

        # A frame may temporarily memoize every distinct raw score. On
        # overflow keep half a cache to amortize future compacting copies.
        if len(self._memo) > self._capacity:
            keep = (self._capacity + 1) // 2
            self._memo = dict(islice(reversed(self._memo.items()), keep))
        return answer
