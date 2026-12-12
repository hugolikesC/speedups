"""Optional bounded reuse of repeated literal transitions for a byte matcher."""

from collections import OrderedDict

if __package__:
    from ._byte_inputs import exact_bytes
else:
    from _byte_inputs import exact_bytes


class Literal:
    """Compile a repeated literal of at least the longest pattern length.

    Retain its first L-1 bytes, the terminal state, and the count at later
    endpoints. Apply it to any incoming state with plan.step(state).
    """

    __slots__ = ('_matcher', '_front', '_entry', '_first', '_tail_hits')

    def __init__(self, matcher, data: bytes, *, entry: int = 0):
        if type(data) is not bytes:
            data = exact_bytes(data, "data must be bytes")
        if len(data) < matcher._longest:
            raise ValueError("literal shorter than the longest pattern")
        self._matcher = matcher
        self._front = data[:max(0, matcher._longest-1)]
        self._entry = entry
        self._first = matcher.step(entry, data)
        self._tail_hits = self._first[1] - matcher.step(entry, self._front)[1]

    def step(self, state: int) -> tuple[int, int]:
        """Return exactly matcher.step(state, original_literal)."""
        if type(state) is int and state == self._entry:
            return self._first
        return self._first[0], self._tail_hits + self._matcher.step(state, self._front)[1]


class SharedLiterals:
    """Optional per-query adapter for archive.count(s) calls.

    Keys compare complete bytes. The budget includes each cache key and
    the retained boundary bytes. Other Python object overhead is additional.
    Create a separate adapter per concurrent reader.
    """

    def __init__(self, matcher, *, max_bytes=2**20, max_entries=128, minimum=256):
        for limit in (max_bytes, max_entries, minimum):
            if type(limit) is not int:
                raise TypeError("cache limits must be integers")
            if limit < 0:
                raise ValueError("negative cache limit")
        self._matcher = matcher
        self._cache = OrderedDict()
        self._minimum = max(minimum, matcher._longest)
        self._max_bytes = max_bytes
        self._max_entries = max_entries
        self._front = max(0, matcher._longest-1)
        self.hits = self.misses = self.stored_bytes = 0

    def clear(self):
        """Release stored literals and reset use counters."""
        self._cache.clear()
        self.hits = self.misses = self.stored_bytes = 0

    def step(self, state: int, data: bytes) -> tuple[int, int]:
        if type(data) is not bytes:
            data = exact_bytes(data, "data must be bytes")
        size = len(data) + self._front
        if (len(data) < self._minimum or size > self._max_bytes
                or not self._max_entries or not self._matcher._longest):
            return self._matcher.step(state, data)
        cache = self._cache
        plan = cache.get(data)
        if plan is not None:
            result = plan.step(state)
            self.hits += 1
            cache.move_to_end(data)
            return result
        # Reuse this actual first visit, even when state is nonzero.
        plan = Literal(self._matcher, data, entry=state)
        self.misses += 1
        while len(cache) >= self._max_entries or self.stored_bytes + size > self._max_bytes:
            key, _ = cache.popitem(last=False)
            self.stored_bytes -= len(key) + self._front
        cache[data] = plan
        self.stored_bytes += size
        return plan.step(state)
