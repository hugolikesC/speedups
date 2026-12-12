"""Reuse read-only projections on snapshots updated by complete edit journals."""
from __future__ import annotations

from collections import OrderedDict
from collections.abc import Callable, Iterable, Iterator, Mapping
from typing import Generic, NamedTuple, TypeVar

V = TypeVar("V")
Value = int | str | bytes
Read = Callable[[str], Value | None]


class TrackedStats(NamedTuple):
    """Successful requests and live cache size for a TrackedMap."""

    hits: int
    evaluations: int
    invalidations: int
    evictions: int
    uncached: int
    entries: int
    edges: int


def _snapshot(data: Mapping, *, editing: bool) -> dict:
    if not isinstance(data, Mapping):
        raise TypeError("expected a mapping")
    changes = dict(data)
    for key, value in changes.items():
        if type(key) is not str:
            raise TypeError("field names must be plain strings")
        if type(value) not in (str, int, bytes) and not (editing and value is None):
            raise TypeError("use plain str, int or bytes values, or None in an edit to delete")
    return changes


class TrackedMap(Generic[V]):
    """Compute fn(request, read) on changing data with exact invalidation.

    The function must be deterministic, obtain all changing inputs via
    read(field) and return a shareable immutable value. A missing field reads
    as None. Send all replacements and deletions through update(). A reader
    expires when its call returns. Use one caller at a time.

    Cache limits count results and distinct (request, field) links. These
    limits do not bound the bytes in field names, state, results or caller
    data. The least recently used cached request is evicted first.
    """

    def __init__(self, fn: Callable[[str, Read], V], initial: Mapping[str, Value], *,
                 max_entries: int = 4096, max_edges: int = 65536):
        if not callable(fn):
            raise TypeError("fn must be callable")
        if any(type(n) is not int or n < 0 for n in (max_entries, max_edges)):
            raise ValueError("max_entries and max_edges must be nonnegative integers")
        self._fn = fn
        self._state = _snapshot(initial, editing=False)
        self._max_entries = max_entries
        self._max_edges = max_edges
        self._cache: OrderedDict[str, tuple[V, dict[str, int]]] = OrderedDict()
        self._users: dict[str, list[str]] = {}
        self._edges = 0
        self._hits = self._evaluations = self._uncached = 0
        self._evictions = self._invalidations = 0
        self._busy = False

    @property
    def stats(self) -> TrackedStats:
        """Cumulative successful requests and the current cache size."""
        return TrackedStats(self._hits, self._evaluations, self._invalidations,
                            self._evictions, self._uncached, len(self._cache), self._edges)

    def _enter(self) -> None:
        if self._busy:
            raise RuntimeError("a TrackedMap operation is already running")
        self._busy = True

    def clear(self) -> None:
        """Forget cached answers and read sets. Keep the data and counters."""
        self._enter()
        try:
            self._cache.clear()
            self._users.clear()
            self._edges = 0
        finally:
            self._busy = False

    def _retire(self, request: str) -> None:
        _, slots = self._cache.pop(request)
        self._edges -= len(slots)
        for field, index in slots.items():
            # Each cache entry knows its slot in the field's dense list.
            # Fill a hole with the last user and fix that user's back-link.
            users = self._users[field]
            tail = users.pop()
            if index < len(users):
                users[index] = tail
                self._cache[tail][1][field] = index
            if not users:
                del self._users[field]

    def update(self, edits: Mapping[str, Value | None]) -> int:
        """Apply replacements and None deletions. Return invalidated answer count.

        Validate all edit types before changing state. Setting an existing
        field to the same value or removing an absent field has no effect.
        """
        self._enter()
        try:
            changes = _snapshot(edits, editing=True)
            before = len(self._cache)
            for key, value in changes.items():
                old = self._state.get(key)
                if type(old) is type(value) and old == value:
                    continue
                users = self._users.get(key)
                while users:
                    self._retire(users[-1])
                if value is None:
                    del self._state[key]
                else:
                    self._state[key] = value
            count = before - len(self._cache)
            self._invalidations += count
            return count
        finally:
            self._busy = False

    def _compute(self, request: str) -> V:
        # None means this evaluation cannot fit. Stop recording links but
        # let the callback finish against exactly the same current snapshot.
        slots: dict[str, int] | None = {} if self._max_entries else None
        active = True
        get = self._state.get
        limit = self._max_edges

        def read(field: str) -> Value | None:
            nonlocal slots
            if not active:
                raise RuntimeError("read() used outside its original evaluation")
            if type(field) is not str:
                raise TypeError("field names must be plain strings")
            if slots is not None and field not in slots:
                if len(slots) == limit:
                    slots = None
                else:
                    slots[field] = 0
            return get(field)

        try:
            value = self._fn(request, read)
        finally:
            active = False
        self._evaluations += 1
        if slots is None:
            self._uncached += 1
            return value

        while len(self._cache) >= self._max_entries or self._edges + len(slots) > limit:
            self._retire(next(iter(self._cache)))
            self._evictions += 1
        for field in slots:
            users = self._users.setdefault(field, [])
            slots[field] = len(users)
            users.append(request)
        self._cache[request] = (value, slots)
        self._edges += len(slots)
        return value

    def __call__(self, requests: Iterable[str]) -> list[V]:
        """Return answers in request order, including duplicate requests."""
        self._enter()
        try:
            out = []
            cache = self._cache
            for key in requests:
                if type(key) is not str:
                    raise TypeError("requests must be plain strings")
                found = cache.get(key)
                if found is None:
                    out.append(self._compute(key))
                else:
                    cache.move_to_end(key)
                    self._hits += 1
                    out.append(found[0])
            return out
        except StopIteration as exc:
            raise RuntimeError("a tracked callback raised StopIteration") from exc
        finally:
            self._busy = False

    def stream(self, frames: Iterable[tuple[Mapping[str, Value | None], Iterable[str]]]
               ) -> Iterator[list[V]]:
        """Apply each edit before its requests and yield one list per frame.

        Committed edits and successful answers survive a later evaluation
        error. The failing request itself is never added to the cache.
        """
        self._enter()
        try:
            iterator = iter(frames)
        finally:
            self._busy = False
        while True:
            self._enter()
            try:
                try:
                    frame = next(iterator)
                except StopIteration:
                    return
                edits, requests = frame
            finally:
                self._busy = False
            self.update(edits)
            yield self(requests)
