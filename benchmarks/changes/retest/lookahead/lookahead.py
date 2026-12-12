"""Bounded eager cache using only the IDs in the current request list."""
from collections import OrderedDict, defaultdict
from heapq import heapify, heappop, heappush


def _snapshot(data, editing):
    result = dict(data)
    for key, value in result.items():
        if type(key) is not str or not (type(value) in (str, int, bytes)
                                        or editing and value is None):
            raise TypeError("expected plain string keys and immutable field values")
    return result


class PanelMap:
    """Cache at most max_entries results. No separate limit on read links.

    The default uses the current list's next uses, breaking ties by LRU.
    The mru control evicts the most recently touched resident on a full miss.
    Inputs must follow the deterministic read-only edit-stream contract.
    """

    def __init__(self, evaluate, initial, *, max_entries=16, policy="panel"):
        if type(max_entries) is not int or max_entries < 1:
            raise ValueError("max_entries must be a positive integer")
        if policy not in ("panel", "mru"):
            raise ValueError("expected panel or mru")
        self._fn = evaluate
        self._state = _snapshot(initial, False)
        self._limit = max_entries
        self._mru = policy == "mru"
        self._cache = OrderedDict()
        self._users = defaultdict(set)
        self._busy = False
        self.evaluations = self.hits = self.evictions = self.invalidations = 0

    @property
    def residents(self):
        """Resident IDs in oldest-touch order between frames."""
        if self._busy:
            raise RuntimeError("frame in progress")
        return tuple(self._cache)

    def _unlink(self, q, entry):
        for key in entry[1]:
            group = self._users[key]
            group.remove(q)
            if not group:
                del self._users[key]

    def update(self, edits):
        """Commit a whole edit and eagerly discard affected answers."""
        if self._busy:
            raise RuntimeError("frame in progress")
        before = len(self._cache)
        for key, value in _snapshot(edits, True).items():
            old = self._state.get(key)
            if type(old) is type(value) and old == value:
                continue
            for q in tuple(self._users.get(key, ())):
                self._unlink(q, self._cache.pop(q))
            if value is None:
                del self._state[key]
            else:
                self._state[key] = value
        lost = before - len(self._cache)
        self.invalidations += lost
        return lost

    def _evaluate(self, q):
        fields = set()
        active = True

        def read(key):
            if not active:
                raise RuntimeError("expired reader")
            if type(key) is not str:
                raise TypeError("expected plain string key")
            fields.add(key)
            return self._state.get(key)

        try:
            answer = self._fn(q, read)
        finally:
            active = False
        self.evaluations += 1
        for key in fields:
            self._users[key].add(q)
        return answer, fields

    def _frame(self, ids):
        # Until the first eviction the order cannot affect any decision.
        idle = self._cache
        following = None
        out = []
        for i, q in enumerate(ids):
            if type(q) is not str:
                raise TypeError("expected plain string ID")
            if following is None:
                entry = idle.get(q)
                if entry is not None:
                    idle.move_to_end(q)
                    self.hits += 1
                    out.append(entry[0])
                    continue
                full = len(idle) == self._limit
            else:
                entry = active.pop(q, None)
                full = len(idle) + len(active) == self._limit

            if entry is None:
                if full:
                    if following is None and not self._mru and i + 1 < len(ids):
                        # Compute next uses in the remaining suffix exactly once.
                        first, active, heap = {}, {}, []
                        following = [None] * len(ids)
                        for j in range(len(ids) - 1, i, -1):
                            future = ids[j]
                            if type(future) is not str:
                                raise TypeError("expected plain string ID")
                            following[j] = first.get(future)
                            first[future] = j
                        following[i] = first.get(q)
                        # Idle entries will not be requested again. Removing
                        # the others preserves the idle entries' recency order.
                        for future, j in first.items():
                            if future in idle:
                                active[future] = idle.pop(future)
                                heap.append(-j)
                        heapify(heap)
                    if idle:
                        victim, old = idle.popitem(last=self._mru)
                    else:
                        # A live next use is strictly later than every stale
                        # heap position, so the maximum must be live.
                        victim = ids[-heappop(heap)]
                        old = active.pop(victim)
                    self._unlink(victim, old)
                    self.evictions += 1
                entry = self._evaluate(q)
            else:
                self.hits += 1
            if following is None or following[i] is None:
                idle[q] = entry
            else:
                active[q] = entry
                heappush(heap, -following[i])
            out.append(entry[0])
        return out

    def __call__(self, requests):
        """Serve exactly one ordered list. No edits occur inside it."""
        if self._busy:
            raise RuntimeError("frame in progress")
        if not isinstance(requests, list):
            raise TypeError("expected one request list")
        self._busy = True
        try:
            return self._frame(requests)
        except BaseException:
            # A partially served frame may have entries outside _cache.
            self._cache.clear()
            self._users.clear()
            raise
        finally:
            self._busy = False

    def stream(self, frames):
        for edits, requests in frames:
            self.update(edits)
            yield self(requests)


def run(evaluate, initial, frames, *, max_entries=16):
    return PanelMap(evaluate, initial, max_entries=max_entries).stream(frames)
