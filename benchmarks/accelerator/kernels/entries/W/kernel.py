"""Online two-stage map with optional field tracking and stable top positions."""

from collections import defaultdict
from heapq import nlargest
from itertools import islice, repeat


def _rank(values, k):
    n = len(values)
    if k == 1:
        return (values.index(max(values)),)
    if n >= 64:
        # Quantization may put all k winners in a single tie. Each search
        # resumes past the last match, so together they scan at most n slots.
        peak = max(values)
        count = values.count(peak)
        if count == n:
            return tuple(range(k))
        if count >= k:
            winners = []
            start = 0
            for _ in range(k):
                pos = values.index(peak, start)
                winners.append(pos)
                start = pos + 1
            return tuple(winners)
    if n >= 256 and k * 32 <= n:
        return tuple(nlargest(k, range(n), key=values.__getitem__))
    return tuple(sorted(range(n), key=values.__getitem__, reverse=True)[:k])


class _Stage:
    """Pick a direct pass, local coalescing, or bounded admission."""

    __slots__ = ("limit", "saved", "wait", "repeats")

    def __init__(self, limit):
        self.limit = limit
        self.saved = {}
        self.wait = 0
        self.repeats = False

    def observe(self, n, distinct, misses):
        # Separate hits within the frame from hits on already valid entries.
        if self.limit:
            self.repeats = (n - distinct) * 5 >= n
            self.wait = 0 if (distinct - misses) * 6 >= distinct else 5

    def _choose(self, keys):
        if self.limit and not self.wait:
            return 2
        if self.limit:
            self.wait -= 1
        n = len(keys)
        if n == 1:
            return 2 if keys[0] in self.saved else 0
        probe = keys if n <= 96 else (
            keys[:16] + keys[16:-16:(n - 32) // 32] + keys[-16:])
        unique = set(probe)
        m = len(probe)
        if self.saved and len(self.saved.keys() & unique) * 12 >= len(unique):
            return 2
        if (m - len(unique)) * 8 >= m or (m < n and self.repeats):
            return 1
        return 0

    def discard(self, gone, unlink):
        if not gone:
            return
        table = self.saved
        whole = len(gone) == len(table)
        if unlink is not None:
            unlink(gone, whole)
        if whole:
            table.clear()
        else:
            for key in gone:
                del table[key]

    def run(self, keys, evaluate, unlink=None):
        # evaluate(keys, keep) needs to track dependencies only on the
        # first keep computations, even on a batch larger than the limit.
        mode = self._choose(keys)
        if mode == 0:
            return evaluate(keys, 0), None

        domain = dict.fromkeys(keys)
        n, size = len(keys), len(domain)
        if mode == 1:
            if self.limit:
                self.repeats = (n - size) * 5 >= n
            if size == n:
                return evaluate(keys, 0), None
            results = evaluate(tuple(domain), 0)
            domain.update(zip(domain, results))
            return tuple(map(domain.__getitem__, keys)), None

        saved = self.saved
        if domain.keys() <= saved.keys():
            missing = ()
        elif saved:
            missing = tuple(key for key in domain if key not in saved)
        else:
            missing = keys if n == size else tuple(domain)
        count = len(missing)
        self.observe(n, size, count)
        table = saved
        if count:
            if len(saved) + count > self.limit:
                # Give current hits priority. Evict off-frame entries in bulk.
                if size == count:
                    self.discard(saved, unlink)
                elif len(saved) != size - count:
                    self.discard([key for key in saved if key not in domain], unlink)
            keep = min(count, self.limit - len(saved))
            results = evaluate(missing, keep)
            if keep == count:
                saved.update(zip(missing, results))
            else:
                saved.update(islice(zip(missing, results), keep))
                if n != count:
                    table = saved.copy()
                    table.update(zip(missing, results))
            if n == count:
                return results, domain if n <= self.limit else None

        return tuple(map(table.__getitem__, keys)), domain if n <= self.limit else None


class _Kernel:
    __slots__ = ("score", "post", "state", "k", "source", "tail",
                 "deps", "users", "order", "domain", "reply", "vector", "floor")

    def __init__(self, score, post, initial, k, capacity):
        self.score, self.post, self.k = score, post, k
        self.state = None if initial is None else initial.copy()
        self.source, self.tail = _Stage(capacity), _Stage(capacity)
        self.deps = {}
        self.users = defaultdict(set)
        self.order = self.domain = self.reply = self.vector = self.floor = None

    def _unlink(self, gone, whole):
        if whole:
            self.users.clear()
            self.deps.clear()
        else:
            for key in gone:
                for field in self.deps.pop(key, ()):
                    users = self.users[field]
                    users.remove(key)
                    if not users:
                        del self.users[field]

    def _post(self, scores, keep):
        return tuple(map(self.post, scores))

    def _compute(self, keys, keep):
        state = self.state
        score = self.score
        if state is None:
            scores = tuple(map(score, keys))
        elif not keep or not state:
            scores = tuple(map(score, keys, repeat(state.__getitem__)))
        else:
            # Reads may branch or repeat. A single closure follows the
            # current key's set, which becomes that key's dependency list.
            def read(field):
                seen.add(field)
                return state[field]

            pending = []
            for key in islice(keys, keep):
                seen = set()
                pending.append(score(key, read))
                if seen:
                    self.deps[key] = seen
                    for field in seen:
                        self.users[field].add(key)
            if keep < len(keys):
                pending.extend(map(score, keys[keep:], repeat(state.__getitem__)))
            scores = tuple(pending)
        return self.tail.run(scores, self._post)[0]

    def _finish(self, values):
        fits = len(values) <= self.source.limit
        if self.k is None:
            if fits:
                self.reply = values
            else:
                self.reply = None
            return values
        if values == self.vector:
            return self.reply
        answer = _rank(values, self.k)
        if fits:
            self.vector, self.reply = values, answer
            self.floor = values[answer[-1]]
        else:
            self.vector = self.reply = self.floor = None
        return answer

    def apply(self, items, changes):
        source = self.source
        same = self.order is not None and items == self.order
        dirty = set()
        if changes:
            state = self.state
            for field, value in changes.items():
                if state[field] != value:
                    state[field] = value
                    dirty.update(self.users.get(field, ()))

        if same and dirty:
            affected = self.domain.keys() & dirty
            # If most of the current keys are stale, let the stage switch
            # to untraced evaluation instead of always repairing this view.
            if 2 * len(affected) > len(self.domain):
                same = False
            else:
                old = {key: source.saved[key] for key in affected}
        if dirty:
            source.discard(dirty, self._unlink)

        if same:
            count = len(old) if dirty else 0
            source.observe(len(items), len(self.domain), count)
            if not count:
                return self.reply
            # Rebuild links even if the projected integer stays unchanged.
            results = self._compute(tuple(old), count)
            source.saved.update(zip(old, results))
            floor = self.floor
            for before, after in zip(old.values(), results):
                if before != after and (
                        floor is None or before >= floor or after >= floor):
                    break
            else:
                # A strict loser changing to another strict loser cannot
                # disturb the ordered winners. The old floor stays exact.
                return self.reply
            return self._finish(tuple(map(source.saved.__getitem__, items)))

        self.order = self.domain = None
        if not items:
            return ()
        values, domain = source.run(items, self._compute, self._unlink)
        if domain is not None:
            self.order, self.domain = items, domain
        return self._finish(values)


def make(score, post, initial, k, capacity):
    return _Kernel(score, post, initial, k, capacity)
