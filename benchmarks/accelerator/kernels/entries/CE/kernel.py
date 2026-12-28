"""Online map and position ranking with delayed dependency indexing."""

from heapq import nlargest
from itertools import chain, islice


class _Watch:
    def __init__(self, initial):
        self.fields = initial.copy()
        self.pending = {}     # source -> observations, until reuse with edits
        self.linked = {}      # source -> names
        self.users = {}       # name -> linked sources
        self.dirty = set()
        self.edited = False

    def replace(self, changes):
        fields = self.fields
        for name, value in changes.items():
            if fields[name] != value:
                fields[name] = value
                self.edited = True
                self.dirty.update(self.users.get(name, ()))

    def link(self, key, observations):
        self.linked[key] = tuple(observations)
        for name in observations:
            users = self.users.get(name)
            if users is None:
                self.users[name] = {key}
            else:
                users.add(key)

    def validate(self, hits):
        # No inverted index until there has been both reuse and a real edit.
        if self.pending:
            fields = self.fields
            for key in self.pending.keys() & hits:
                recorded = self.pending.pop(key)
                for name, value in recorded.items():
                    if fields[name] != value:
                        self.dirty.add(key)
                        break
                else:
                    self.link(key, recorded)
        if not self.dirty:
            return ()
        stale = self.dirty & hits
        self.dirty.difference_update(stale)
        return stale

    def unlink(self, key):
        for name in self.linked.pop(key, ()):
            users = self.users[name]
            users.remove(key)
            if not users:
                del self.users[name]

    def evaluate(self, score, key, returning):
        fields = self.fields
        recorded = {}

        def read(name):
            value = fields[name]
            recorded[name] = value
            return value

        result = score(key, read)
        if returning:
            self.unlink(key)
            self.link(key, recorded)
        else:
            self.pending[key] = recorded
        return result

    def drop(self, key):
        self.dirty.discard(key)
        if self.pending.pop(key, None) is None:
            self.unlink(key)


class _Bank:
    """Reserve slots before calling callbacks. Age by excess distinct demand."""

    def __init__(self, capacity, watch=None):
        self.limit = capacity
        self.watch = watch
        self.data = {}
        self.recent = set()
        self.previous = set()
        self.debt = self.tick = self.cursor = 0
        self.batch = max(1, capacity // 4)

    def _age(self, excess):
        # Charge at most one tick per frame, even for a very long sweep.
        self.debt += excess
        if self.debt < self.batch:
            return
        self.debt = 0
        self.tick += 1
        if self.tick % 2:
            return
        if self.tick == 6:
            self.previous = self.recent
            self.recent = set()
            self.tick = 0
        keep = self.previous | self.recent
        if len(keep) < len(self.data):
            if self.watch is not None:
                for key in self.data.keys() - keep:
                    self.watch.drop(key)
            self.data = {key: self.data[key] for key in keep}

    def reserve(self, frame):
        """Frame contains distinct keys mapped to None. Return table and hits."""
        if not self.limit:
            return self.data, ()
        table = self.data
        if table:
            hits = table.keys() & frame.keys()
            if hits and len(self.recent) < len(table):
                self.recent.update(hits)
        else:
            hits = ()
        excess = len(table) + len(frame) - len(hits) - self.limit
        if excess > 0 and table:
            self._age(excess)
            table = self.data
        if len(frame) == len(hits) or len(table) == self.limit:
            return table, hits
        if len(table) + len(frame) - len(hits) <= self.limit:
            if not table:
                self.data = frame
                return frame, hits
            for key in frame:
                table.setdefault(key, None)
        else:
            # Vary the trial window so the head of a long scan cannot
            # monopolize admission on every pass. Never allocate by capacity.
            start = self.cursor % len(frame)
            for key in chain(islice(frame, start, None), islice(frame, start)):
                start += 1
                table.setdefault(key, None)
                if len(table) == self.limit:
                    break
            self.cursor = start % len(frame)
        return table, hits


class _Stream:
    def __init__(self, score, post, initial, k, capacity):
        self.score = score
        self.post = post
        self.k = k
        self.watch = None if initial is None else _Watch(initial)
        self.sources = _Bank(capacity, self.watch)
        self.posts = _Bank(capacity)

    def apply(self, items, changes):
        watch = self.watch
        if changes:
            if self.sources.limit:
                watch.replace(changes)
            else:
                watch.fields.update(changes)
        if not items:
            return ()

        output = dict.fromkeys(items)
        if not self.sources.limit or (
            not self.sources.data and len(output) <= self.sources.limit
        ):
            self._first(output)
        else:
            output = self._resolve(output)
        scores = tuple(map(output.__getitem__, items))
        k = self.k
        if k is None:
            return scores
        positions = range(len(scores))
        if k == 1:
            return (max(positions, key=scores.__getitem__),)
        if k * 8 < len(scores):
            return tuple(nlargest(k, positions, key=scores.__getitem__))
        return tuple(sorted(positions, key=scores.__getitem__, reverse=True)[:k])

    def _first(self, output):
        # A fitting first frame also bounds the number of distinct post inputs.
        # With zero capacity the very same pass only builds local dictionaries.
        score, post, watch = self.score, self.post, self.watch
        retain = self.sources.limit
        direct = None if watch is None else watch.fields.__getitem__
        posts = {}
        for key in output:
            if watch is None:
                raw = score(key)
            elif retain:
                raw = watch.evaluate(score, key, False)
            else:
                raw = score(key, direct)
            value = posts.get(raw)
            if value is None:
                posts[raw] = value = post(raw)
            output[key] = value
        if retain:
            self.sources.data = output
            self.posts.data = posts

    def _resolve(self, output):
        watch = self.watch
        saved, hits = self.sources.reserve(output)
        stale = ()
        if hits and watch is not None and watch.edited:
            stale = watch.validate(hits)
            for key in stale:
                saved[key] = None
        if len(hits) == len(output) and not stale:
            return saved
        score = self.score
        direct = None if watch is None else watch.fields.__getitem__
        missing = {}
        for key in output:
            value = saved.get(key)
            if value is not None:
                output[key] = value
            elif watch is None:
                missing[key] = score(key)
            elif key in saved:
                missing[key] = watch.evaluate(score, key, key in hits)
            else:
                missing[key] = score(key, direct)

        if missing:
            transformed = dict.fromkeys(missing.values())
            posts, _ = self.posts.reserve(transformed)
            post = self.post
            for raw in transformed:
                value = posts.get(raw)
                if value is None:
                    value = post(raw)
                    if raw in posts:
                        posts[raw] = value
                transformed[raw] = value
            for key, raw in missing.items():
                value = transformed[raw]
                output[key] = value
                if key in saved:
                    saved[key] = value

        return output


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
