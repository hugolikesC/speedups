"""Online mapping and ranking with shared dynamic dependency sets."""

from heapq import nlargest
from itertools import repeat


def _reply(values, k):
    if k is None:
        return values
    if k == 1:
        return (values.index(max(values)),)
    positions = range(len(values))
    if 16 * k < len(values):
        return tuple(nlargest(k, positions, key=values.__getitem__))
    return tuple(sorted(positions, key=values.__getitem__, reverse=True)[:k])


class _Direct:
    def __init__(self, score, post, fields, k):
        self.score = score
        self.post = post
        self.fields = fields
        self.k = k

    def apply(self, items, changes):
        if self.fields is None:
            raw = map(self.score, items)
        else:
            self.fields.update(changes)
            raw = map(self.score, items, repeat(self.fields.__getitem__))
        return _reply(tuple(map(self.post, raw)), self.k)


class _Reads(dict):
    """A refresh shares this read-through projection across a whole group."""

    def __init__(self, fields):
        super().__init__()
        self.fields = fields

    def __missing__(self, name):
        value = self[name] = self.fields[name]
        return value


class _Values(dict):
    """Key to final integer. Ordinary hits need no Python membership checks."""

    def __init__(self, score, post, fields):
        super().__init__()
        self.score = score
        self.post = post
        self.fields = fields
        self.limit = None
        self.reset_groups()
        if fields is not None:
            seen = self.seen = set()

            def read(name):
                seen.add(name)
                return fields[name]

            self.read = read

    def reset_groups(self):
        self.groups = {}
        self.by_field = {}
        self.split = set()
        self.recent = self.members = None

    def link(self, signature, members):
        self.groups[signature] = members
        for name in signature:
            self.by_field.setdefault(name, set()).add(signature)

    def compute(self, key):
        if self.fields is None:
            raw = self.score(key)
        elif self.limit is not None and len(self) >= self.limit:
            # This oversized frame has already overflowed on this miss.
            # Its table will be discarded. Share duplicate results locally.
            raw = self.score(key, self.fields.__getitem__)
        else:
            seen = self.seen
            seen.clear()
            raw = self.score(key, self.read)
            if seen:
                # A run of equivalent read sets shares one immutable set,
                # one list and one collection of reverse links.
                if seen != self.recent:
                    signature = frozenset(seen)
                    members = self.groups.get(signature)
                    if members is None:
                        members = []
                        self.link(signature, members)
                    self.recent, self.members = signature, members
                self.members.append(key)
        result = self[key] = self.post(raw)
        return result

    __missing__ = compute

    def refresh_group(self, signature, members, bound):
        reads = _Reads(self.fields)
        raw = map(self.score, members, repeat(reads.__getitem__))
        updated = tuple(map(self.post, raw))
        if reads:
            union = frozenset(reads)
            dest = self.groups.get(union)
            if dest is None:
                self.link(union, members)
            else:
                dest.extend(members)
            if union != signature:
                # Newly divergent branches can over-invalidate the group.
                # Trace separately on its next invalidation.
                self.split.add(union)
        previous = tuple(map(self.__getitem__, members))
        if previous == updated:
            return True
        self.update(zip(members, updated))
        return bound is not None and max(previous) < bound and max(updated) < bound

    def detach(self, changes):
        """Apply the complete batch and unlink each affected group once."""
        fields = self.fields
        index = self.by_field
        hit = set()
        for name, value in changes.items():
            if fields[name] != value:
                fields[name] = value
                if name in index:
                    hit.update(index[name])
        if not hit:
            return ()
        groups = self.groups
        split = self.split
        if len(hit) == len(groups) and not split:
            self.reset_groups()
            return groups.items()
        self.recent = self.members = None
        dirty = []
        for signature in hit:
            dirty.append((None if signature in split else signature, groups.pop(signature)))
            split.discard(signature)
            for name in signature:
                buckets = index[name]
                buckets.remove(signature)
                if not buckets:
                    del index[name]
        return dirty

    def restrict(self, items, values):
        """On overflow keep the current view if its entire order fits."""
        groups = self.groups
        split = self.split
        self.clear()
        self.reset_groups()
        if self.limit is None:
            self.update(zip(items, values))
            keep = self.__contains__
            for signature, members in groups.items():
                retained = list(filter(keep, members))
                if retained:
                    self.link(signature, retained)
                    if signature in split:
                        self.split.add(signature)


class _Stream:
    def __init__(self, score, post, fields, k, capacity):
        self.table = _Values(score, post, fields)
        self.k = k
        self.capacity = capacity
        self.items = self.answer = self.bound = None
        self.live = None
        self.covered = True

    def _repair(self, dirty):
        """Refresh only dirty participants. Decide if the old answer survives."""
        if not self.covered and self.live is None:
            self.live = set(self.items)
        live = self.live
        table = self.table
        compute = table.compute
        bound = self.bound
        reuse = True
        for signature, members in dirty:
            if (signature is not None and len(members) >= 8
                    and (live is None or live.issuperset(members))):
                if not table.refresh_group(signature, members, bound):
                    reuse = False
                continue
            for key in members:
                if live is not None and key not in live:
                    del table[key]
                    continue
                old = table[key]
                new = compute(key)
                if old != new and (bound is None or old >= bound or new >= bound):
                    reuse = False
        return reuse

    def apply(self, items, changes):
        table = self.table
        dirty = table.detach(changes) if changes else ()
        same = items == self.items
        if same:
            if not dirty or self._repair(dirty):
                return self.answer
        else:
            for _, members in dirty:
                for key in members:
                    del table[key]
            self.covered = not table
            self.live = None

        capacity = self.capacity
        table.limit = capacity if len(items) > capacity else None
        values = tuple(map(table.__getitem__, items))
        answer = _reply(values, self.k)
        if len(table) > capacity:
            table.restrict(items, values)
            self.covered = True
            self.live = None
        if table.limit is None:
            self.items, self.answer = items, answer
            if self.k is not None:
                self.bound = values[answer[-1]]
        else:
            self.items = self.answer = self.bound = None
        return answer


def make(score, post, initial, k, capacity):
    fields = initial.copy() if initial is not None else None
    if capacity == 0:
        return _Direct(score, post, fields, k)
    return _Stream(score, post, fields, k, capacity)
