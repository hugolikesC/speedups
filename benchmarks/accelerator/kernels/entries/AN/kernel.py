"""Online evaluation with frame-based reuse credits at both stages."""

from collections import Counter, defaultdict
from itertools import islice


class _Credits:
    """Choose residents before scoring, charging at most once per busy frame."""

    __slots__ = ("limit", "keep", "hot", "grace")

    def __init__(self, limit):
        self.limit = limit
        self.keep = set()
        self.hot = set()
        self.grace = set()

    def select(self, requests, demand):
        """Return true if temporary entries must be discarded after this frame."""
        old = self.keep
        fresh = demand - old
        if not fresh:
            self.hot.update(demand)
            return False
        returning = demand - fresh
        pressure = len(old) + len(fresh) > self.limit
        repeated = set()
        if len(requests) > len(demand):
            counts = Counter(requests)
            candidates = demand if pressure else fresh
            repeated = {x for x in candidates if counts[x] > 1}

        if not pressure:
            self.hot.update(returning)
            self.grace.update(repeated)
            old.update(fresh)
            return False

        # Repetition in this frame can dislodge stale residents even if the
        # old keys also occur once in a scan. A cold scan alone cannot.
        if len(repeated) > self.limit:
            chosen = {x for x, _ in counts.most_common(self.limit)}
        else:
            chosen = repeated.copy()
            for tier in (returning, self.hot, self.grace, fresh, old):
                room = self.limit - len(chosen)
                if not room:
                    break
                available = tier - chosen
                if len(available) <= room:
                    chosen.update(available)
                else:
                    chosen.update(islice(available, room))
        self.grace = (self.hot | repeated) & chosen
        self.hot = returning & chosen
        self.keep = chosen
        return True


def _reply(items, values, k):
    if k is None:
        return tuple(map(values.__getitem__, items))
    scores = list(map(values.__getitem__, items))
    if k == 1:
        return (scores.index(max(scores)),)
    order = sorted(range(len(items)), key=scores.__getitem__, reverse=True)
    return tuple(order[:k])


class _Stream:
    def __init__(self, score, post, initial, k, capacity):
        self.score = score
        self.post = post
        self.fields = None if initial is None else initial.copy()
        self.k = k
        self.capacity = capacity
        self.sources = _Credits(capacity)
        self.intermediate = _Credits(capacity)
        self.values = {}
        self.converted = {}
        self.deps = {}
        self.watch = defaultdict(set)
        self.last = None
        self.promoted = False

    def _unlink(self, x):
        for name in self.deps.pop(x):
            bucket = self.watch[name]
            bucket.remove(x)
            if not bucket:
                del self.watch[name]

    def _replace(self, changes, previous):
        """Revoke old traces and save only answers needed for equality testing."""
        if not self.watch:
            self.fields.update(changes)
            return None
        dirty = set()
        for name, value in changes.items():
            if value != self.fields[name]:
                self.fields[name] = value
                listeners = self.watch.get(name)
                if listeners:
                    dirty.update(listeners)
        if not dirty:
            return None
        prior = {}
        for x in dirty:
            value = self.values.pop(x)
            self._unlink(x)
            if previous is not None and x in previous:
                prior[x] = value
        return prior

    def _fill(self, missing, values):
        score, post, fields = self.score, self.post, self.fields
        kept = self.sources.keep
        converted = self.converted if self.capacity else {}
        requests = []
        trace = set()

        def read(name):
            trace.add(name)
            return fields[name]

        direct = None if fields is None else fields.__getitem__
        for x in missing:
            if fields is None:
                raw = score(x)
            elif x not in kept:
                # A one-frame result never needs invalidation.
                raw = score(x, direct)
            else:
                raw = score(x, read)
                if trace:
                    self.deps[x] = tuple(trace)
                    for name in trace:
                        self.watch[name].add(x)
                    trace.clear()

            final = converted.get(raw)
            if final is None:
                converted[raw] = final = post(raw)
            values[x] = final
            if self.capacity:
                requests.append(raw)

        if self.capacity and self.intermediate.select(requests, set(requests)):
            self.converted = {y: converted[y] for y in self.intermediate.keep}

    def apply(self, items, changes):
        last = self.last
        same = last is not None and items == last[0]
        prior = self._replace(changes, last[1] if same else None) if changes else None
        if same:
            # No source admission or aging between identical frames.
            if not self.promoted:
                self.sources.hot.update(last[1])
                self.promoted = True
            if not prior:
                return last[2]
            self._fill(prior, self.values)
            # The new trace is already installed even if its final value agrees.
            if all(self.values[x] == v for x, v in prior.items()):
                return last[2]
            answer = _reply(items, self.values, self.k)
            self.last = (items, last[1], answer)
            return answer

        self.last = None
        if not items:
            return ()
        demand = set(items)
        if not self.capacity:
            values = {}
            self._fill(demand, values)
            return _reply(items, values, self.k)

        pressure = self.sources.select(items, demand)
        values = self.values
        kept = self.sources.keep
        if pressure and self.deps:
            # Evicted answers remain usable for this snapshot without links.
            for x in self.deps.keys() - kept:
                self._unlink(x)
        missing = demand.difference(values)
        if missing:
            self._fill(missing, values)
        answer = _reply(items, values, self.k)
        if pressure:
            self.values = {x: values[x] for x in kept if x in values}
        if len(items) <= self.capacity and demand <= kept:
            self.last = (items, demand, answer)
            self.promoted = False
        return answer


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
