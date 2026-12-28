"""Online pure scoring with admission before dependency recording."""

from collections import Counter, OrderedDict, defaultdict
from operator import itemgetter


class _Bank:
    """Only confirmed keys compete for protected places during a sweep."""

    __slots__ = ("limit", "values", "protected", "trial", "edges")

    def __init__(self, limit):
        self.limit = limit
        self.values = {}
        self.protected = OrderedDict()
        self.trial = OrderedDict()
        self.edges = {}

    def remove(self, key):
        value = self.values.pop(key)
        for group in self.edges.pop(key, ()):
            group.discard(key)
            if not group:
                group.clear()  # Release an empty subscriber table after churn.
        return value

    def plan(self, counts, stale=()):
        """Fill hits in place and return retained and temporary miss lists."""
        protected, trial = self.protected, self.trial
        repeated, new = [], []
        hits = 0
        for key, frequency in counts.items():
            value = self.values.get(key)
            if value is None:
                if frequency > 1 or key in stale:
                    repeated.append(key)
                else:
                    new.append(key)
                continue
            counts[key] = value
            hits += 1
            if key in trial:
                del trial[key]
                protected[key] = None
            else:
                protected.move_to_end(key)

        if not repeated and not new:
            return (), ()
        # Current hits are at the back and cannot be evicted. Reserve one
        # place for discovery if the protected set has inactive members.
        chosen = repeated[:self.limit - hits]
        room = self.limit - len(chosen)
        if new and room > hits:
            room -= 1
        while len(protected) > room:
            self.remove(protected.popitem(last=False)[0])
        free = self.limit - len(protected) - len(chosen)
        probes = new[:free]
        while len(trial) + len(probes) > free:
            self.remove(trial.popitem(last=False)[0])
        protected.update(dict.fromkeys(chosen))
        trial.update(dict.fromkeys(probes))
        return chosen + probes, repeated[len(chosen):] + new[len(probes):]

    def one_post(self, value, post):
        """The same policy for a single post input, without a batch plan."""
        result = self.values.get(value)
        if result is None:
            if len(self.values) == self.limit:
                queue = self.trial or self.protected
                del self.values[queue.popitem(last=False)[0]]
            self.trial[value] = None
            result = self.values[value] = post(value)
        elif value in self.trial:
            del self.trial[value]
            self.protected[value] = None
        else:
            self.protected.move_to_end(value)
        return result


def _render(items, scores, k):
    if len(items) == 1:
        return (scores[items[0]],) if k is None else (0,)
    values = itemgetter(*items)(scores)
    if k is None:
        return values
    if k == 1:
        return (values.index(max(values)),)
    # Stable sorting of positions preserves increasing position on every tie.
    order = sorted(range(len(items)), key=values.__getitem__, reverse=True)
    return tuple(order[:k])


class _Stream:
    __slots__ = ("_score", "_post", "_fields", "_k", "_source", "_transform",
                 "_users", "_seen", "_read", "_direct", "_view")

    def __init__(self, score, post, initial, k, capacity):
        self._score, self._post, self._k = score, post, k
        self._fields = None if initial is None else initial.copy()
        self._source = _Bank(capacity)
        self._transform = _Bank(capacity)
        self._view = None
        if initial is not None:
            fields = self._fields

            def direct(field_name):
                return fields[field_name]

            self._direct = direct
            if not capacity:
                return
            self._users = defaultdict(set)
            self._seen = set()
            remember = self._seen.add

            def read(field_name):
                remember(field_name)
                return fields[field_name]

            self._read = read

    def _replace(self, changes):
        fields, source = self._fields, self._source
        stale = {}
        for name, value in changes.items():
            if fields[name] == value:
                continue
            fields[name] = value
            group = self._users.get(name)
            while group:
                key = group.pop()
                source.protected.pop(key, None)
                source.trial.pop(key, None)
                stale[key] = source.remove(key)
        return stale

    def _fill(self, retained, temporary):
        """Score each miss once. Only retained misses need a read trace."""
        score, source = self._score, self._source
        if self._fields is None:
            raw = {key: score(key) for key in retained}
            for key in temporary:
                raw[key] = score(key)
        else:
            seen, users, read = self._seen, self._users, self._read
            raw = {}
            for key in retained:
                raw[key] = score(key, read)
                if seen:
                    groups = tuple(map(users.__getitem__, seen))
                    for group in groups:
                        group.add(key)
                    source.edges[key] = groups
                    seen.clear()
            direct = self._direct
            for key in temporary:
                raw[key] = score(key, direct)

        if len(raw) == 1:
            key, value = next(iter(raw.items()))
            target = source.values if retained else raw
            target[key] = self._transform.one_post(value, self._post)
            return raw

        transformed = Counter(raw.values())
        keep, skip = self._transform.plan(transformed)
        post = self._post
        for value in keep:
            transformed[value] = self._transform.values[value] = post(value)
        for value in skip:
            transformed[value] = post(value)
        for key in retained:
            source.values[key] = transformed[raw[key]]
        for key in temporary:
            raw[key] = transformed[raw[key]]
        return raw

    def _uncached(self, items, changes):
        fields = self._fields
        if fields is not None:
            fields.update(changes)
            read = self._direct
        if not items:
            return ()
        scores = dict.fromkeys(items)
        post_values = {}
        for key in scores:
            value = self._score(key) if fields is None else self._score(key, read)
            result = post_values.get(value)
            if result is None:
                result = post_values[value] = self._post(value)
            scores[key] = result
        return _render(items, scores, self._k)

    def apply(self, items, changes):
        source = self._source
        if not source.limit:
            return self._uncached(items, changes)
        stale = self._replace(changes) if changes else ()
        if self._view is not None:
            previous, members, answer, pending = self._view
            if previous == items:
                if pending:
                    # First replay confirms trial entries even with no edits.
                    for key in members & source.trial.keys():
                        del source.trial[key]
                        source.protected[key] = None
                    self._view = (items, members, answer, False)
                if not stale:
                    return answer
                dirty = members.intersection(stale)
                if not dirty:
                    return answer
                # Each stale member just freed its own place. Reinstall its
                # dependencies even when postprocessing conceals a change.
                source.protected.update(dict.fromkeys(dirty))
                self._fill(dirty, ())
                if all(source.values[key] == stale[key] for key in dirty):
                    return answer
                answer = _render(items, source.values, self._k)
                self._view = (items, members, answer, False)
                return answer
            self._view = None
        if not items:
            return ()

        requests = Counter(items)
        retained, temporary = source.plan(requests, stale)
        if retained or temporary:
            results = self._fill(retained, temporary)
            for key in retained:
                requests[key] = source.values[key]
            for key in temporary:
                requests[key] = results[key]
        answer = _render(items, requests, self._k)
        if not temporary and len(items) <= source.limit:
            self._view = (items, set(requests), answer, bool(retained and source.trial))
        return answer


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
