"""Share equivalent concurrent reads and optionally retain successful results."""
from __future__ import annotations

import asyncio
import math
from collections import OrderedDict
from dataclasses import dataclass
from typing import Awaitable, Callable, Generic, Hashable, Iterable, TypeVar, cast

K = TypeVar("K", bound=Hashable)
V = TypeVar("V")


@dataclass(frozen=True)
class FlightStats:
    """Counts of actual loader starts, shared waits, and stored hits."""

    started: int
    joined: int
    batch_duplicates: int
    hits: int
    failures: int
    active: int
    cached: int


@dataclass
class _Flight(Generic[V]):
    task: asyncio.Task[V]
    users: int = 0


class SingleFlight(Generic[K, V]):
    """One underlying load per equivalent key, scoped to one event loop.

    Use for independent, idempotent reads. All callers for a key receive the
    same object. Include every isolation, version, and permission boundary in
    the key, and return immutable values. A positive ttl opts into storing
    completed values. Never call back into this pool from its loader.
    """

    def __init__(
        self,
        load: Callable[[K], Awaitable[V]],
        *,
        concurrency: int = 16,
        ttl: float = 0,
        max_entries: int = 256,
    ):
        if type(concurrency) is not int or concurrency < 1:
            raise ValueError("concurrency must be a positive integer")
        if type(max_entries) is not int or max_entries < 1:
            raise ValueError("max_entries must be a positive integer")
        if ttl < 0 or not math.isfinite(ttl):
            raise ValueError("ttl must be finite and nonnegative")
        self._load = load
        self._limit = concurrency
        self._gate = asyncio.Semaphore(concurrency)
        self._ttl = ttl
        self._max = max_entries
        self._loop: asyncio.AbstractEventLoop | None = None
        self._closed = False
        self._current: dict[K, _Flight[V]] = {}
        self._tasks: set[asyncio.Task[V]] = set()
        self._cache: OrderedDict[K, tuple[float, V]] = OrderedDict()
        # With a uniform TTL, completion order is also expiration order.
        # It can differ from recency when an old result is read again.
        self._expiry: OrderedDict[K, None] = OrderedDict()
        self._started = self._joined = self._hits = self._failures = self._duplicates = 0

    def _bind(self) -> asyncio.AbstractEventLoop:
        loop = asyncio.get_running_loop()
        if self._loop is None:
            self._loop = loop
        elif self._loop is not loop:
            raise RuntimeError("use a separate SingleFlight for each event loop")
        return loop

    @property
    def stats(self) -> FlightStats:
        """Cached counts stored slots, including expired slots until removed."""
        return FlightStats(
            self._started, self._joined, self._duplicates, self._hits,
            self._failures, len(self._tasks), len(self._cache)
        )

    def invalidate(self, key: K) -> None:
        """Old waiters may finish, but a new read must start afresh."""
        self._bind()
        self._current.pop(key, None)
        self._cache.pop(key, None)
        self._expiry.pop(key, None)

    def clear(self) -> None:
        """Detach all running reads without cancelling existing waiters."""
        self._bind()
        self._current.clear()
        self._cache.clear()
        self._expiry.clear()

    async def _run(self, key: K) -> V:
        # Also register the task before calling user code under eager task factories.
        await asyncio.sleep(0)
        async with self._gate:
            self._started += 1
            try:
                value = await self._load(key)
            except Exception:
                self._failures += 1
                raise
        entry = self._current.get(key)
        if self._ttl and entry is not None and entry.task is asyncio.current_task():
            now = asyncio.get_running_loop().time()
            if len(self._cache) >= self._max:
                oldest = next(iter(self._expiry))
                if self._cache[oldest][0] <= now:
                    self._expiry.popitem(last=False)
                    del self._cache[oldest]
                else:
                    evicted, _ = self._cache.popitem(last=False)
                    del self._expiry[evicted]
            self._cache[key] = (now + self._ttl, value)
            self._expiry[key] = None
        return value

    def _finished(self, key: K, task: asyncio.Task[V]) -> None:
        self._tasks.discard(task)
        entry = self._current.get(key)
        if entry is not None and entry.task is task:
            del self._current[key]
        if not task.cancelled():
            # Retrieve exceptions even when the last waiter left as the task failed.
            task.exception()

    async def get(self, key: K) -> V:
        """Join an active load. Cancelling one waiter leaves the others intact."""
        loop = self._bind()
        if self._closed:
            raise RuntimeError("SingleFlight is closed")
        if asyncio.current_task() in self._tasks:
            raise RuntimeError("a loader cannot wait on its own SingleFlight pool")
        if self._ttl:
            stored = self._cache.get(key)
            if stored is not None:
                if stored[0] > loop.time():
                    self._cache.move_to_end(key)
                    self._hits += 1
                    return stored[1]
                del self._cache[key]
                del self._expiry[key]
        entry = self._current.get(key)
        if entry is None or entry.task.done():
            task = loop.create_task(self._run(key))
            self._tasks.add(task)
            self._current[key] = entry = _Flight(task)
            task.add_done_callback(lambda t: self._finished(key, t))
        else:
            self._joined += 1
        entry.users += 1
        try:
            return await asyncio.shield(entry.task)
        finally:
            entry.users -= 1
            if not entry.users and not entry.task.done():
                if self._current.get(key) is entry:
                    del self._current[key]
                entry.task.cancel()

    async def get_many(self, keys: Iterable[K]) -> list[V]:
        """Load each distinct input once and restore original order and multiplicity.

        The batch is finite and materialized. Worker count is bounded by concurrency.
        On failure cancel this batch's workers. Other batches retain their own waits.
        """
        self._bind()
        if self._closed:
            raise RuntimeError("SingleFlight is closed")
        if asyncio.current_task() in self._tasks:
            raise RuntimeError("a loader cannot wait on its own SingleFlight pool")
        order: list[int] | None = None
        original: tuple[K, ...] = ()
        if type(keys) in (list, tuple):
            # A list can change while the workers await I/O. Snapshot its order.
            original = tuple(keys)
            pending: dict[K, object] = dict.fromkeys(original)
            self._duplicates += len(original) - len(pending)
        else:
            # A generator may create a new, large equal object for every duplicate.
            # Retain one key and one shared ordinal per distinct value.
            slots: dict[K, int] = {}
            order = [slots.setdefault(key, len(slots)) for key in keys]
            self._duplicates += len(order) - len(slots)
            pending = cast(dict[K, object], slots)
        queue = iter(pending)

        async def worker() -> None:
            for key in queue:
                # Replacing an existing value leaves iteration order unchanged.
                pending[key] = await self.get(key)

        workers = [asyncio.create_task(worker()) for _ in range(min(self._limit, len(pending)))]
        try:
            await asyncio.gather(*workers)
        finally:
            for task in workers:
                if not task.done():
                    task.cancel()
            if workers:
                await asyncio.gather(*workers, return_exceptions=True)
        # Every placeholder has been replaced after a successful gather.
        values = cast(dict[K, V], pending)
        if order is None:
            return [values[k] for k in original]
        distinct = list(values.values())
        return [distinct[i] for i in order]

    async def aclose(self) -> None:
        """Stop accepting work and await cancellation of all underlying tasks."""
        self._bind()
        if asyncio.current_task() in self._tasks:
            raise RuntimeError("a loader cannot close its own SingleFlight pool")
        self._closed = True
        self.clear()
        tasks = tuple(self._tasks)
        for task in tasks:
            task.cancel()
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
            self._tasks.difference_update(tasks)

    async def __aenter__(self) -> SingleFlight[K, V]:
        self._bind()
        if self._closed:
            raise RuntimeError("SingleFlight is closed")
        return self

    async def __aexit__(self, *_: object) -> None:
        await self.aclose()
