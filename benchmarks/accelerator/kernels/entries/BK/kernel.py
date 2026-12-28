"""Online maps and stable top-k results with a protected, repairable prefix."""

from collections import deque
from heapq import heapify, heappop, heappush, nlargest
from itertools import islice


def _rank(values, count):
    positions = range(len(values))
    if count * 8 < len(values):
        return tuple(nlargest(count, positions, key=values.__getitem__))
    return tuple(sorted(positions, key=values.__getitem__, reverse=True)[:count])


class _Prefix:
    """One bounded layout. Build its reverse index only on a repair."""

    def __init__(self, keys, data, k):
        self.keys = keys
        self.sites = None
        self.heads = None
        self.live = None
        self.k = None if k is None else min(k, len(keys))
        self.out = data if k is None else _rank(data, self.k)
        self.data = data

    def _index(self):
        sites = {}
        for pos, key in enumerate(self.keys):
            sites.setdefault(key, []).append(pos)
        self.sites = sites
        if self.k is None:
            self.data = list(self.out)
        else:
            self.data = {key: self.data[group[0]] for key, group in sites.items()}

    def repair(self, pending, cache, compute, fresh):
        if self.sites is None:
            self._index()
        sites = self.sites
        data = self.data
        if self.k is None:
            changed = False
            for key in pending:
                group = sites.get(key)
                if group is None:
                    continue
                value = cache[key]
                if value is None:
                    value = compute(key, True, fresh)
                if data[group[0]] != value:
                    for pos in group:
                        data[pos] = value
                    changed = True
            if changed:
                self.out = tuple(data)
            return

        # An old winner or possible new winner is detectable using the
        # first site alone, even if the key occurs at many positions.
        boundary = self.out[-1]
        floor = data[self.keys[boundary]]
        rerank = False
        heads = self.heads
        limit = 2 * len(sites)
        for key in pending:
            group = sites.get(key)
            if group is None:
                continue
            value = cache[key]
            if value is None:
                value = compute(key, True, fresh)
            old = data[key]
            if value == old:
                continue
            first = group[0]
            high = max(old, value)
            if high > floor or (high == floor and first <= boundary):
                rerank = True
            data[key] = value
            if heads is not None:
                if len(heads) == limit:
                    # Discard accumulated obsolete heads. Rebuild only if
                    # something can affect the current winning positions.
                    heads = None
                    self.live = None
                else:
                    head = self.live[key] = (-value, first)
                    heappush(heads, head)
        self.heads = heads
        if rerank:
            if heads is None:
                self.live = {x: (-data[x], group[0]) for x, group in sites.items()}
                self.heads = list(self.live.values())
                heapify(self.heads)
            self.out = self._merge_groups()

    def _merge_groups(self):
        # The next position is either the best unused group head or the
        # best continuation of a group already started. Open runs lazily.
        heads = self.heads
        restore = []
        runs = []
        winners = []
        while len(winners) < self.k:
            if heads and (not runs or heads[0] < runs[0]):
                head = heappop(heads)
                level, pos = head
                # The private record distinguishes a later return to the
                # same value from a stale record with an equal priority.
                if self.live[self.keys[pos]] is not head:
                    continue
                restore.append(head)
                offset = 0
            else:
                level, pos, offset = heappop(runs)
            winners.append(pos)
            group = self.sites[self.keys[pos]]
            offset += 1
            if offset < len(group):
                heappush(runs, (level, group[offset], offset))
        for head in restore:
            heappush(heads, head)
        return tuple(winners)

    def extend(self, tail, cache, k):
        if k is None:
            return self.out + tail
        winners = self.out
        keys = self.keys
        width = len(winners)
        if width == k and max(tail) <= cache[keys[winners[-1]]]:
            return winners
        # Omitted prefix sites already have k better prefix sites. All
        # suffix positions follow the prefix on an equal score.
        candidates = tuple(cache[keys[i]] for i in winners) + tail
        shift = len(keys) - width
        return tuple(winners[i] if i < width else i + shift
                     for i in _rank(candidates, k))


class _Kernel:
    def __init__(self, score, post, initial, k, capacity):
        self.score = score
        self.post = post
        self.fields = None if initial is None else initial.copy()
        self.k = k
        self.cap = capacity
        self.cache = {}       # key -> final integer, or None when invalid
        self.stale = set()    # includes invalid entries outside the layout
        self.deps = {}
        self.followers = {}
        self.pending = set()  # dirty since the protected prefix was last used
        self.posts = {}
        self.fifo = deque()
        self.prefix = None
        self.missed = False

    def _replace(self, changes):
        affected = set()
        for field, value in changes.items():
            if self.fields[field] != value:
                self.fields[field] = value
                affected.update(self.followers.get(field, ()))
        for key in affected:
            self.cache[key] = None
        self.stale.update(affected)
        self.pending.update(affected)

    def _unlink(self, key):
        for field in self.deps.pop(key, ()):
            users = self.followers[field]
            users.remove(key)
            if not users:
                del self.followers[field]

    def _compute(self, key, keep, fresh):
        if self.fields is None:
            raw = self.score(key)
        elif not keep:
            raw = self.score(key, self.fields.__getitem__)
        else:
            fields = self.fields
            used = set()

            def read(field):
                used.add(field)
                return fields[field]

            raw = self.score(key, read)
            if self.deps.get(key) != used:
                self._unlink(key)
                self.deps[key] = used
                for field in used:
                    self.followers.setdefault(field, set()).add(key)

        value = self.posts.get(raw)
        if value is None:
            value = fresh.get(raw)
            if value is None:
                value = fresh[raw] = self.post(raw)
        if keep:
            self.cache[key] = value
            self.stale.discard(key)
        return value

    def _batch(self, items, promote, fresh):
        cache = self.cache
        cap = self.cap
        if len(items) == 1 and not promote:
            key = items[0]
            value = cache.get(key)
            if value is None:
                value = self._compute(key, key in cache or len(cache) < cap, fresh)
            return (value,)
        if not self.stale and cache:
            try:
                return tuple(map(cache.__getitem__, items))
            except KeyError:
                pass

        batch = dict.fromkeys(items)
        for index, key in enumerate(batch):
            value = cache.get(key)
            if value is None:
                keep = key in cache or len(cache) < cap or (promote and index < cap)
                value = self._compute(key, keep, fresh)
            batch[key] = value

        # Defer evictions until the entire scan has used the old cache.
        # The first cap distinct keys cover the whole protected prefix.
        if len(cache) > cap:
            pinned = set(islice(batch, cap))
            for key in tuple(cache):
                if key not in pinned:
                    del cache[key]
                    self.stale.discard(key)
                    self._unlink(key)
                    if len(cache) == cap:
                        break
        return tuple(map(batch.__getitem__, items))

    def _admit_posts(self, fresh):
        if len(fresh) >= self.cap:
            self.posts = dict(islice(fresh.items(), self.cap))
            self.fifo = deque(self.posts)
        else:
            while len(self.posts) + len(fresh) > self.cap:
                del self.posts[self.fifo.popleft()]
            self.posts.update(fresh)
            self.fifo.extend(fresh)

    def apply(self, items, changes):
        if changes:
            self._replace(changes)
        if not items:
            return ()
        cap = self.cap
        k = self.k
        fresh = {}
        if not cap:
            data = self._batch(items, False, fresh)
            return data if k is None else _rank(data, k)

        head = items if len(items) <= cap else items[:cap]
        prefix = self.prefix
        if prefix is not None and prefix.keys == head:
            self.missed = False
            if self.pending:
                prefix.repair(self.pending, self.cache, self._compute, fresh)
                self.pending.clear()
            result = prefix.out
            if len(items) > cap:
                tail = self._batch(items[cap:], False, fresh)
                result = prefix.extend(tail, self.cache, k)
        elif prefix is None or self.missed:
            data = self._batch(items, True, fresh)
            self.pending.clear()
            self.missed = False
            self.prefix = prefix = _Prefix(head, data[:cap], k)
            result = prefix.out
            if len(items) > cap:
                result = prefix.extend(data[cap:], self.cache, k)
        else:
            # Allow an intervening request without displacing the layout.
            self.missed = True
            data = self._batch(items, False, fresh)
            result = data if k is None else _rank(data, k)

        if fresh:
            self._admit_posts(fresh)
        return result


def make(score, post, initial, k, capacity):
    return _Kernel(score, post, initial, k, capacity)
