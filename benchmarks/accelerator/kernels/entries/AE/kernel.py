"""Online pure map and stable position ranking with an adaptive second stage."""

from itertools import islice, repeat


class _Memo(dict):
    __slots__ = ("post",)

    def __init__(self, post):
        self.post = post

    def __missing__(self, value):
        result = self.post(value)
        self[value] = result
        return result


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)


class _Stream:
    def __init__(self, score, post, initial, k, capacity):
        self.score = score
        self.memo = _Memo(post)
        self.k = k
        self.limit = capacity
        self.fields = None if initial is None else initial.copy()
        self.users = {} if initial is None else {name: set() for name in initial}
        self.links = {}
        self.values = {}
        self.frame = self.active = self.vector = self.reply = self.cut = None
        self.prefix = None

    def _post(self, raw, size):
        # After the first eight probes, at least one in four must have
        # hit before we double the number probed. Otherwise call post directly.
        memo = self.memo
        lookup = memo.__getitem__
        if size <= 8:
            results = tuple(map(lookup, raw))
        else:
            before = len(memo)
            batch = list(map(lookup, islice(raw, 8)))
            while len(batch) < size and 4 * (len(memo) - before) <= 3 * len(batch):
                batch.extend(map(lookup, islice(raw, len(batch))))
            if len(batch) < size:
                batch.extend(map(memo.post, raw))
            results = tuple(batch)

        if len(memo) > self.limit:
            # Keep a recent half-generation to amortize the next compaction.
            fresh = _Memo(memo.post)
            tail = list(islice(reversed(memo), (self.limit + 1) // 2))
            for key in reversed(tail):
                fresh[key] = memo[key]
            self.memo = fresh
        return results

    def _watched(self, keys, keep):
        score = self.score
        get = self.fields.__getitem__
        touched = set()

        def read(name):
            touched.add(name)
            return get(name)

        for key in keys:
            if keep is not None and key not in keep:
                yield score(key, get)
                continue
            touched.clear()
            value = score(key, read)
            if touched:
                self.links[key] = tuple(touched)
                for name in touched:
                    self.users[name].add(key)
            yield value

    def _unlink(self, key):
        for name in self.links.pop(key, ()):
            self.users[name].remove(key)

    def _replace(self, resident):
        for key in tuple(self.links):
            if key not in resident:
                self._unlink(key)
        self.values = resident

    def _evaluate(self, keys, keep):
        if self.fields is None:
            raw = map(self.score, keys)
        elif not self.limit:
            raw = map(self.score, keys, repeat(self.fields.__getitem__))
        else:
            raw = self._watched(keys, keep)
        return self._post(raw, len(keys))

    def apply(self, items, changes):
        values = self.values
        same = items == self.frame
        dirty = set()
        for name, value in changes.items():
            if self.fields[name] != value:
                self.fields[name] = value
                dirty.update(self.users[name])
        if same and not dirty:
            return self.reply
        for key in dirty:
            self._unlink(key)

        k = self.k
        limit = self.limit
        vector = None
        if same:
            # Every current key is resident. Remove stale off-screen entries.
            needed = []
            for key in dirty:
                if key in self.active:
                    needed.append(key)
                else:
                    del values[key]
            if not needed:
                return self.reply

            # Re-establish dependencies even when the post value is unchanged.
            stable = True
            for key, new in zip(needed, self._evaluate(needed, None)):
                old = values[key]
                if old == new:
                    continue
                values[key] = new
                if not stable:
                    continue
                if k is None or old > self.cut or new > self.cut:
                    stable = False
                elif old == self.cut or new == self.cut:
                    # A tie strictly beyond the last winning position cannot
                    # enter the answer. Account for every copy of this key.
                    if self.prefix is None:
                        self.prefix = set(islice(items, self.reply[-1] + 1))
                    if key in self.prefix:
                        stable = False
            if stable:
                return self.reply
            active = self.active
        else:
            for key in dirty:
                del values[key]
            active = dict.fromkeys(items)
            needed = [key for key in active if key not in values] if values else active
            keep = None
            if len(active) > limit and self.fields is not None:
                keep = set(islice(active, limit))
            if needed:
                results = self._evaluate(needed, keep)
                pairs = zip(needed, results)
                if len(needed) == len(items):
                    # First occurrence order already is position order.
                    vector = results
                if vector is not None and len(values) + len(needed) > limit:
                    values = dict(islice(pairs, limit))
                    self._replace(values)
                else:
                    values.update(pairs)

        if vector is None:
            vector = tuple(map(values.__getitem__, items))
        if len(values) > limit:
            # Rebuild to release the temporary table, including its spare space.
            self._replace({key: values[key] for key in islice(active, limit)})

        if k is None:
            answer = vector
        elif vector == self.vector:
            # A different order of inputs may give the same ordered values.
            answer = self.reply
        elif k == 1:
            answer = (vector.index(max(vector)),)
        elif vector[0] == vector[-1] and vector.count(vector[0]) == len(vector):
            answer = tuple(range(k))
        else:
            answer = tuple(sorted(range(len(vector)), key=vector.__getitem__, reverse=True)[:k])

        self.prefix = None
        if limit and len(items) <= limit:
            self.frame, self.active = items, active
            self.vector, self.reply = vector, answer
            self.cut = None if k is None else vector[answer[-1]]
        else:
            self.frame = self.active = self.vector = self.reply = self.cut = None
        return answer
