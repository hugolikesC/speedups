"""Online ordered maps and stable top-k queries over integer keys."""

from itertools import islice
from math import isqrt


class _Posts(dict):
    """Memoize only score values selected for sharing."""

    def __init__(self, post):
        super().__init__()
        self.post = post

    def __missing__(self, value):
        answer = self.post(value)
        self[value] = answer
        return answer


class _Projection:
    def __init__(self, post, capacity):
        self.memo = _Posts(post)
        self.capacity = capacity
        self.tested = 0
        self.hits = 0
        self.skip = 0

    def project(self, scores):
        n = len(scores)
        memo = self.memo
        if n >= 32:
            # Probe across the batch. Two internal collisions or a substantial
            # overlap with earlier batches warrant probing the full sequence.
            stride = isqrt(n) // 2
            sample = scores[::stride]
            unique = set(sample)
            if (len(sample) - len(unique) < 2 and
                    (not memo or 8 * sum(v in memo for v in unique) < len(sample))):
                # No per-score memo lookup on this path.
                out = list(map(memo.post, scores))
                if self.capacity:
                    memo.update(zip(sample, out[::stride]))
                    self.skip = 48
            else:
                out = list(map(memo.__getitem__, scores))
                self.skip = 0
            self.tested = self.hits = 0
        elif not self.capacity and len(set(scores)) == n:
            return list(map(memo.post, scores))
        elif self.skip >= n:
            self.skip -= n
            return list(map(memo.post, scores))
        else:
            # Count reuse across several sparse repairs. A cold window earns
            # a bounded run of direct post calls before the next probe.
            before = len(memo)
            out = list(map(memo.__getitem__, scores))
            if self.capacity:
                self.tested += n
                self.hits += n - (len(memo) - before)
                if self.tested >= 16:
                    self.skip = 48 if 8 * self.hits < self.tested else 0
                    self.tested = self.hits = 0

        if not self.capacity:
            memo.clear()
        elif len(memo) > self.capacity:
            # Evict in blocks to amortize rebuilding the dictionary.
            recent = list(islice(reversed(memo), (self.capacity + 1) // 2))
            self.memo = _Posts(memo.post)
            self.memo.update((v, memo[v]) for v in reversed(recent))
        return out


def _rank(values, k, boundary):
    if k == 1:
        return (values.index(max(values)),)
    if boundary is not None and 4 * k <= len(values):
        # Even after arbitrary edits, the previous cutoff is a useful pivot.
        above = [i for i, v in enumerate(values) if v > boundary]
        need = k - len(above)
        if need <= 0:
            above.sort(key=values.__getitem__, reverse=True)
            return tuple(above[:k])
        if values.count(boundary) >= need:
            above.sort(key=values.__getitem__, reverse=True)
            pos = -1
            for _ in range(need):
                pos = values.index(boundary, pos + 1)
                above.append(pos)
            return tuple(above)
    order = sorted(range(len(values)), key=values.__getitem__, reverse=True)
    return tuple(order[:k])


class _Kernel:
    def __init__(self, score, post, initial, k, capacity):
        self.score = score
        self._projection = _Projection(post, capacity)
        self.fields = None if initial is None else initial.copy()
        self.k = k
        self.capacity = capacity
        self.answers = {}
        self.paths = {}
        self.users = {} if initial is None or not capacity else {f: set() for f in initial}
        self.last = None
        self.members = None
        self.reply = None
        self.boundary = None

    def _drop(self, keys):
        for x in keys:
            del self.answers[x]
            for f in self.paths.pop(x, ()):
                self.users[f].remove(x)

    def _evaluate(self, keys, retain):
        score = self.score
        fields = self.fields
        if fields is None:
            raw = list(map(score, keys))
        elif not retain:
            read = fields.__getitem__
            raw = [score(x, read) for x in keys]
        else:
            touched = set()

            def read(f):
                touched.add(f)
                return fields[f]

            raw = []
            for x in keys[:retain]:
                raw.append(score(x, read))
                if touched:
                    self.paths[x] = tuple(touched)
                    for f in touched:
                        self.users[f].add(x)
                    touched.clear()

            if retain < len(keys):
                direct = fields.__getitem__
                raw.extend(score(x, direct) for x in keys[retain:])

        out = self._projection.project(raw)
        self.answers.update(zip(keys[:retain], out))
        return out

    def apply(self, items, changes):
        cap = self.capacity
        table = self.answers
        same = self.last == items
        if same and not changes:
            return self.reply
        dirty = set()
        if changes:
            if cap:
                for f, value in changes.items():
                    if self.fields[f] != value:
                        self.fields[f] = value
                        dirty.update(self.users[f])
            else:
                self.fields.update(changes)

        values = None
        if same:
            if not dirty:
                return self.reply
            keys = tuple(self.members.intersection(dirty))
            old = list(map(table.__getitem__, keys))
            self._drop(dirty)
            if not keys:
                return self.reply
            fresh = self._evaluate(keys, len(keys))
            if fresh == old:
                return self.reply
            cut = self.boundary
            if cut is not None and all(a == b or a < cut and b < cut
                                       for a, b in zip(old, fresh)):
                return self.reply
            members = self.members
        else:
            if dirty:
                self._drop(dirty)
            members = set(items)
            missing = members.difference(table) if table else members
            if missing:
                # Keep current hits first. Spill excess misses into a local
                # table and avoid capturing paths that cannot survive.
                hits = len(members) - len(missing)
                if len(table) + len(missing) > cap and hits < len(table):
                    self._drop(table.keys() - members)
                retain = min(len(missing), cap - len(table))
                cold = len(missing) == len(items)
                keys = items if cold else tuple(missing)
                fresh = self._evaluate(keys, retain)
                if cold:
                    # Every position was a distinct miss, already in order.
                    values = tuple(fresh)
                elif retain < len(keys):
                    table = table.copy()
                    table.update(zip(keys[retain:], fresh[retain:]))

        if values is None:
            values = tuple(map(table.__getitem__, items))
        if self.k is None:
            result = values
        else:
            result = _rank(values, self.k, self.boundary)
            if cap:
                self.boundary = values[result[-1]]

        if cap and len(items) <= cap:
            self.last, self.members, self.reply = items, members, result
        else:
            self.last = self.members = self.reply = None
        return result


def make(score, post, initial, k, capacity):
    return _Kernel(score, post, initial, k, capacity)
