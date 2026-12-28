"""Bounded, frame-aware reuse for pure integer maps and position rankings."""

from collections import Counter, OrderedDict
from itertools import compress, repeat
from operator import ne


class _Admission:
    """Rotate credit buckets once per oversubscribed frame, never per miss."""

    __slots__ = ("limit", "credit", "buckets", "recent")

    def __init__(self, capacity):
        self.limit = capacity
        self.credit = {}  # key -> its bucket, so aging needs no relabeling
        self.buckets = [OrderedDict(), {}, {}, {}, {}, {}]
        self.recent = set()

    def _promote(self, keys):
        active = self.buckets[5]
        where = self.credit
        for x in keys:
            previous = where[x]
            if previous is not active:
                del previous[x]
                active[x] = None
                where[x] = active

    def _age(self):
        b = self.buckets
        # Each entry drains into the cold FIFO at most once per admission
        # or promotion. All positive tiers move down by swapping references.
        if b[1]:
            b[0].update(b[1])
            for x in b[1]:
                self.credit[x] = b[0]
        b[1:] = b[2:] + [{}]

    def plan(self, demand):
        where = self.credit
        b = self.buckets
        room = self.limit - len(where)
        incoming = [[], [], [], []]
        hits = []
        for x, freq in demand.items():
            if x in where:
                hits.append(x)
            else:
                incoming[3 if freq >= 3 else freq].append(x)
        if len(demand) - len(hits) > room:
            self._promote(self.recent)
            self.recent.clear()
            self._age()
        self._promote(hits)

        # A newcomer can evict an idle resident of equal or lower credit.
        # Process higher tiers first so no newcomer evicts another one.
        bottom = 0
        evicted = []
        for tier in (3, 2, 1):
            group = incoming[tier]
            if not group:
                continue
            while room < len(group):
                while bottom <= tier and not b[bottom]:
                    bottom += 1
                if bottom > tier:
                    group = group[:room]
                    break
                victim, _ = b[bottom].popitem() if bottom else b[0].popitem(last=False)
                del where[victim]
                evicted.append(victim)
                room += 1
            target = b[tier]
            for x in group:
                target[x] = None
                where[x] = target
            room -= len(group)
        return evicted


def _rank(values, k):
    if k == 1:
        return (values.index(max(values)),)
    n = len(values)
    if n >= 32:
        common = values[n // 2]
        if common == values[0] or common == values[-1] or common == values[n // 4]:
            ties = values.count(common)
            if ties == n:
                return tuple(range(k))
            if n - ties <= n // 16:
                # Retain exceptional positions in input order. Only sort
                # the ones on the side of the tie that we actually need.
                flags = values if common == 0 else map(ne, values, repeat(common))
                exceptions = list(compress(range(n), flags))
                result = [i for i in exceptions if values[i] > common]
                result.sort(key=values.__getitem__, reverse=True)
                if len(result) >= k:
                    return tuple(result[:k])
                stop = min(k, len(result) + ties)
                start = 0
                for i in exceptions:
                    if i - start >= stop - len(result):
                        break
                    result.extend(range(start, i))
                    start = i + 1
                result.extend(range(start, start + stop - len(result)))
                if len(result) < k:
                    tail = [i for i in exceptions if values[i] < common]
                    tail.sort(key=values.__getitem__, reverse=True)
                    result.extend(tail[:k - len(result)])
                return tuple(result)
    return tuple(sorted(range(n), key=values.__getitem__, reverse=True)[:k])


class _Stream:
    __slots__ = ("score", "post", "fields", "k", "sources", "raws", "values",
                 "transformed", "uses", "users")

    def __init__(self, score, post, initial, k, capacity):
        self.score = score
        self.post = post
        self.fields = None if initial is None else initial.copy()
        self.k = k
        self.sources = _Admission(capacity)
        self.raws = _Admission(capacity)
        self.values = {}
        self.transformed = {}
        self.uses = {}
        self.users = {}

    def _drop(self, key):
        self.values.pop(key, None)
        for name in self.uses.pop(key, ()):
            subscribers = self.users[name]
            subscribers.remove(key)
            if not subscribers:
                del self.users[name]

    def _change(self, changes):
        affected = set()
        for name, value in changes.items():
            if self.fields[name] != value:
                self.fields[name] = value
                affected.update(self.users.get(name, ()))
        for key in affected:
            self._drop(key)

    def _missing(self, keys, admitted):
        score = self.score
        if self.fields is None:
            return {x: score(x) for x in keys}
        lookup = self.fields.__getitem__
        if not admitted:
            return {x: score(x, lookup) for x in keys}
        seen = set()

        def read(name):
            seen.add(name)
            return lookup(name)

        raw = {}
        for x in keys:
            if x not in admitted:
                raw[x] = score(x, lookup)
                continue
            raw[x] = score(x, read)
            if seen:
                self.uses[x] = tuple(seen)
                for name in seen:
                    subscribed = self.users.get(name)
                    if subscribed is None:
                        self.users[name] = {x}
                    else:
                        subscribed.add(x)
                seen.clear()
        return raw

    def _transform(self, raw):
        post = self.post
        if not self.raws.limit:
            return {v: post(v) for v in dict.fromkeys(raw.values())}
        demand = Counter(raw.values())
        saved = self.transformed
        for v in self.raws.plan(demand):
            del saved[v]
        keep = self.raws.credit
        answers = {}
        for v in demand:
            value = saved.get(v)
            if value is None:
                value = post(v)
                if v in keep:
                    saved[v] = value
            answers[v] = value
        return answers

    def _fill(self, items):
        policy = self.sources
        if policy.limit:
            demand = Counter(items)
            for x in policy.plan(demand):
                self._drop(x)
        else:
            demand = dict.fromkeys(items)
        keep = policy.credit
        saved = self.values
        missing = (x for x in demand if x not in saved)
        raw = self._missing(missing, keep)
        answers = self._transform(raw)
        # Use the resident mapping directly unless some keys are transient.
        if len(demand) <= policy.limit and all(x in keep for x in raw):
            frame = saved
        else:
            frame = {x: saved[x] for x in demand if x in saved}
        for x, v in raw.items():
            value = answers[v]
            frame[x] = value
            if frame is not saved and x in keep:
                saved[x] = value
        return tuple(map(frame.__getitem__, items))

    def apply(self, items, changes):
        if changes:
            self._change(changes)
        if not items:
            return ()
        if self.values:
            try:
                values = tuple(map(self.values.__getitem__, items))
            except KeyError:
                pass
            else:
                if len(self.sources.recent) < len(self.sources.credit):
                    self.sources.recent.update(items)
                return values if self.k is None else _rank(values, self.k)
        values = self._fill(items)
        return values if self.k is None else _rank(values, self.k)


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
