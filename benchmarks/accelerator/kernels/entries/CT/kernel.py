"""Online maps and stable top positions with shared dependency sets."""

from heapq import nlargest
from itertools import islice


class _Posts(dict):
    def __init__(self, post):
        super().__init__()
        self.post = post

    def __missing__(self, raw):
        value = self[raw] = self.post(raw)
        return value

    def trim(self, limit):
        if not limit:
            self.clear()
        elif len(self) > limit:
            keep = [(x, self[x]) for x in islice(reversed(self), limit)]
            self.clear()
            self.update(reversed(keep))


class _Values(dict):
    """Final values by source key. Each live signature owns a set of keys."""

    def __init__(self, score, post, initial):
        super().__init__()
        self.score = score
        self.posts = _Posts(post)
        self.groups = {}
        self.index = {}
        self.broad = False
        self.lookup = None
        if initial is not None:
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
        elif not self.admit:
            # Either the whole cohort is conservative, or this key
            # cannot reach the retained prefix.
            raw = self.score(key, self.lookup)
        else:
            self.admit -= 1
            self.seen.clear()
            raw = self.score(key, self.read)
            signature = frozenset(self.seen)
            members = self.groups.get(signature)
            if members is None:
                self.groups[signature] = members = set()
                for name in signature:
                    self.index.setdefault(name, set()).add(signature)
            members.add(key)
        value = self[key] = self.posts[raw]
        return value

    def _unlink(self, signature):
        for name in signature:
            links = self.index[name]
            links.remove(signature)
            if not links:
                del self.index[name]
        return self.groups.pop(signature)

    def replace(self, changes):
        """Return removed keys for sparse repair, or None for a full flush."""
        if not changes:
            return ()
        changed = set()
        fields = self.fields
        for name, value in changes.items():
            if fields[name] != value:
                fields[name] = value
                changed.add(name)
        if not changed:
            return ()

        groups = self.groups
        rewrite = 2 * len(changed) >= len(fields)
        if len(changed) >= len(groups):
            affected = [s for s in groups if not changed.isdisjoint(s)]
        else:
            affected = set()
            for name in changed:
                affected.update(self.index.get(name, ()))

        if len(affected) == len(groups):
            self.broad = rewrite
            self.clear()
            groups.clear()
            self.index.clear()
            return None

        if self.broad:
            # The implicit group is the complement of the precise groups.
            # Any real change expires it. Recover only proven survivors.
            for signature in affected:
                self._unlink(signature)
            keep = {key: self[key] for members in groups.values() for key in members}
            self.broad = rewrite and 2 * len(keep) <= len(self)
            if len(keep) == len(self):
                return ()
            self.clear()
            self.update(keep)
            return None

        if not affected:
            return ()
        removed = []
        for signature in affected:
            removed.extend(self._unlink(signature))
        self.broad = rewrite and 2 * len(removed) >= len(self)
        for key in removed:
            del self[key]
        return removed

    def trim(self, items, limit):
        if len(self) > limit:
            if limit:
                keep = (set(items) if len(items) <= limit else
                        set(islice(dict.fromkeys(items), limit)))
                retained = {key: self[key] for key in keep}
                self.clear()
                self.update(retained)
                for signature, members in tuple(self.groups.items()):
                    members.intersection_update(keep)
                    if not members:
                        self._unlink(signature)
            else:
                self.clear()
        self.posts.trim(limit)


def _top(values, k):
    if k == 1:
        return (values.index(max(values)),)
    indices = range(len(values))
    if 32 * k < len(values):
        return tuple(nlargest(k, indices, key=values.__getitem__))
    return tuple(sorted(indices, key=values.__getitem__, reverse=True)[:k])


class _Stream:
    def __init__(self, score, post, initial, k, capacity):
        self.cache = _Values(score, post, initial)
        self.k = k
        self.limit = capacity
        self.layout = self.positions = self.values = self.reply = None

    def _patch(self, removed):
        # Build the scatter index only when a layout actually repeats
        # with a partial invalidation.
        if self.positions is None:
            positions = {}
            for i, key in enumerate(self.layout):
                positions.setdefault(key, []).append(i)
            self.positions = positions

        k = self.k
        values = self.values
        if k is not None:
            edge = self.reply[-1]
            cutoff = values[edge]
        touched = []
        for key in removed:
            locations = self.positions.get(key)
            if locations is None:
                continue
            value = self.cache[key]
            if values[locations[0]] == value:
                continue
            if k is None and not touched:
                values = list(values)
            for i in locations:
                values[i] = value
            touched.extend(locations)

        if not touched:
            return self.reply
        if k is None:
            return tuple(values)
        if 2 * (k + len(touched)) < len(values):
            # Unchanged losers cannot beat the old last winner. If k
            # candidates still reach it, all new winners are in this union.
            pool = set(self.reply)
            pool.update(touched)
            eligible = sorted(i for i in pool if values[i] > cutoff or
                              (values[i] == cutoff and i <= edge))
            if len(eligible) >= k:
                eligible.sort(key=values.__getitem__, reverse=True)
                return tuple(eligible[:k])
        return _top(values, k)

    def apply(self, items, changes):
        cache = self.cache
        limit = self.limit
        if not limit and changes:
            cache.fields.update(changes)
            removed = ()
        else:
            removed = cache.replace(changes)
        same = items == self.layout
        if same and removed == ():
            return self.reply

        # Misses arrive in item order on a gather. The first limit distinct
        # requests include at most limit misses. A patch fits in full.
        cache.admit = 0 if cache.broad else limit
        if same and removed is not None and len(removed) * 4 <= len(items):
            reply = self._patch(removed)
        else:
            if not same:
                self.positions = None
            values = map(cache.__getitem__, items)
            if self.k is None:
                reply = tuple(values)
            else:
                values = list(values)
                if same and values == self.values:
                    reply = self.reply
                else:
                    reply = _top(values, self.k)
                self.values = values if len(items) <= limit else None

        cache.trim(items, limit)
        if limit and len(items) <= limit:
            self.layout = items
            self.reply = reply
            if self.k is None:
                self.values = reply
        else:
            self.layout = self.values = self.positions = self.reply = None
        return reply


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
