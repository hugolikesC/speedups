"""Bounded asynchronous I/O scheduling for cooperative coroutines.

Use a separate Pool and Controller for each independently limited resource.
The callable receives a Job and returns any value. Only an explicit
Throttled exception is retried. An ordinary exception ends that job.
"""

from __future__ import annotations

import asyncio
import heapq
import math
from collections import deque
from collections.abc import AsyncIterable, AsyncIterator, Awaitable, Callable, Iterable, Mapping
from dataclasses import dataclass
from typing import Generic, TypeVar, cast

if __package__:
    from .fair import FairQueue
    from .limits import Controller, _deadline, _seconds
else:
    from fair import FairQueue
    from limits import Controller, _deadline, _seconds

T = TypeVar("T")
U = TypeVar("U")


def _positive(name: str, value: int) -> int:
    if type(value) is not int or value < 1:
        raise ValueError(f"{name} must be a positive integer")
    return value


class Throttled(Exception):
    """The operation was declined and it is safe to attempt it again.

    retry_after is a nonnegative duration in seconds from receipt. It is
    a lower bound on the shared pause, including on the last attempt.
    """

    def __init__(self, retry_after: float | None = None):
        self.retry_after = (None if retry_after is None
                            else _seconds("retry_after", retry_after, allow_zero=True))
        super().__init__(self.retry_after)


@dataclass(frozen=True, slots=True)
class Job(Generic[T]):
    """Label and carry a payload. Labels need not be unique within a pool."""
    key: str
    payload: T
    cost: int = 1
    tenant: str = "default"

    def __post_init__(self) -> None:
        if not isinstance(self.key, str) or not self.key:
            raise ValueError("key must be a nonempty string")
        if not isinstance(self.tenant, str) or not self.tenant:
            raise ValueError("tenant must be a nonempty string")
        _positive("cost", self.cost)


@dataclass(frozen=True, slots=True)
class Outcome(Generic[T, U]):
    job: Job[T]
    value: U | None
    error: Exception | None
    attempts: int
    submitted_at: float
    started_at: float
    finished_at: float

    @property
    def ok(self) -> bool:
        return self.error is None

    @property
    def elapsed(self) -> float:
        """Time since admission to the pool, including queue and retry delays."""
        return self.finished_at - self.submitted_at

    def unwrap(self) -> U:
        """Return the operation value or raise its terminal error."""
        if self.error is not None:
            raise BaseException.with_traceback(self.error, None)
        return cast(U, self.value)


@dataclass(slots=True)
class Stats:
    submitted: int = 0
    succeeded: int = 0
    failed: int = 0
    cancelled: int = 0
    attempts: int = 0
    retries: int = 0
    throttled: int = 0
    charged_units: int = 0
    peak_pending: int = 0
    peak_running: int = 0


class _Handle(asyncio.Future[Outcome[T, U]]):
    """Notify the queue synchronously so a cancelled head never uses a turn."""

    def __init__(self, notify: Callable[[], None]):
        super().__init__()
        self.notify: Callable[[], None] | None = notify

    def cancel(self, msg=None) -> bool:
        if not super().cancel(msg):
            return False
        if self.notify is not None:
            self.notify()
        return True


@dataclass(slots=True)
class _Entry(Generic[T, U]):
    job: Job[T]
    handle: _Handle[T, U]
    submitted: float
    started: float = 0.0
    attempts: int = 0
    ticket: int | None = None
    task: asyncio.Task[U] | None = None
    stopping: bool = False

    def stop(self) -> bool:
        """A second cancellation would interrupt the first one's cleanup."""
        if self.task is None or self.stopping:
            return False
        self.stopping = self.task.cancel()
        return self.stopping


class Pool(Generic[T, U]):
    """One bounded queue with a shared adaptive or fixed admission controller.

    Enter once with 'async with'. Normal exit drains submissions. An exceptional
    exit cancels them. A cancelled handle retains its slot until active work
    has actually stopped. The controller must be exclusive to this pool.
    """

    def __init__(
        self,
        operation: Callable[[Job[T]], Awaitable[U]],
        controller: Controller,
        *,
        capacity: int = 64,
        max_attempts: int = 4,
        retry_delay: float = 0.05,
        retry_cap: float = 5.0,
        timeout: float | None = None,
        actual_cost: Callable[[Job[T], U], int] | None = None,
        weights: Mapping[str, int] | None = None,
        max_bypass: int = 8,
    ):
        if not callable(operation):
            raise TypeError("operation must be callable")
        self.capacity = _positive("capacity", capacity)
        self.max_attempts = _positive("max_attempts", max_attempts)
        self._base = _seconds("retry_delay", retry_delay)
        self._cap = _seconds("retry_cap", retry_cap)
        if self._cap < self._base:
            raise ValueError("retry_cap must be at least retry_delay")
        self._timeout = None if timeout is None else _seconds("timeout", timeout)
        if actual_cost is not None and not callable(actual_cost):
            raise TypeError("actual_cost must be callable")
        self._actual_cost = actual_cost
        self._ready = FairQueue(weights=weights, max_bypass=max_bypass)
        self.controller = controller
        self.stats = Stats()
        self._operation = operation
        self._entries: dict[int, _Entry[T, U]] = {}
        self._delayed: list[tuple[float, int]] = []
        self._cancel: deque[int] = deque()
        self._completed: deque[int] = deque()
        self._runner: asyncio.Task[None] | None = None
        self._closing = False

    @property
    def pending(self) -> int:
        """All accepted work, including delayed retries and active operations."""
        return len(self._entries)

    async def __aenter__(self) -> Pool[T, U]:
        if self._runner is not None or self.controller.in_flight:
            raise RuntimeError("pool already used or controller busy")
        self._loop = asyncio.get_running_loop()
        self._slots = asyncio.Semaphore(self.capacity)
        self._wake = asyncio.Event()
        self._runner = self._loop.create_task(self._drive())
        return self

    async def __aexit__(self, exc_type, exc, traceback) -> None:
        await self.aclose(cancel=exc_type is not None)

    async def aclose(self, *, cancel: bool = False) -> None:
        """Reject further work and wait until all outstanding jobs are settled."""
        if self._runner is None:
            return
        self._closing = True
        if cancel:
            self._cancel_all()
        self._wake.set()
        interrupted = None
        while not self._runner.done():
            try:
                await asyncio.shield(self._runner)
            except asyncio.CancelledError as exc:
                interrupted = exc
                self._cancel_all()
        self._runner.result()
        if interrupted is not None:
            raise interrupted

    def _cancel_all(self) -> None:
        for entry in self._entries.values():
            entry.handle.cancel()
        self._wake.set()

    async def submit(self, job: Job[T]) -> asyncio.Future[Outcome[T, U]]:
        """Wait for bounded storage, then return an individually cancellable handle."""
        if self._runner is None or self._closing or self._loop is not asyncio.get_running_loop():
            raise RuntimeError("submit requires an open pool on this event loop")
        if not isinstance(job, Job):
            raise TypeError("submit expects a Job")
        if job.cost > self.controller.units:
            raise ValueError("job cost exceeds the entire unit window")
        await self._slots.acquire()
        if self._closing:
            self._slots.release()
            raise RuntimeError("pool closed during submit")
        key = self.stats.submitted

        def on_cancel():
            self._ready.remove(key)
            self._cancel.append(key)
            self._wake.set()

        try:
            handle = _Handle(on_cancel)
            entry = _Entry(job, handle, self._loop.time())
            self._ready.add(key, job.tenant, job.cost)
        except BaseException:
            self._slots.release()
            raise
        self._entries[key] = entry
        self.stats.submitted += 1
        self.stats.peak_pending = max(self.stats.peak_pending, self.pending)

        self._wake.set()
        return handle

    async def results(self, jobs: Iterable[Job[T]]) -> AsyncIterator[Outcome[T, U]]:
        """Read lazily and yield in completion order with bounded output storage."""
        source = iter(jobs)
        completed: asyncio.Queue[asyncio.Future[Outcome[T, U]]] = asyncio.Queue()
        live = set()
        exhausted = False
        try:
            while True:
                while not exhausted and len(live) < self.capacity:
                    try:
                        item = next(source)
                    except StopIteration:
                        exhausted = True
                        break
                    future = await self.submit(item)
                    live.add(future)
                    future.add_done_callback(completed.put_nowait)
                if not live:
                    return
                future = await completed.get()
                live.remove(future)
                yield future.result()
        finally:
            for future in live:
                future.cancel()

    async def stream(self, jobs: AsyncIterable[Job[T]]) -> AsyncIterator[Outcome[T, U]]:
        """Keep pulling an async source without delaying already completed jobs.

        A single producer waits for a free output slot before pulling each
        item. The consumer owns the source and is responsible for closing it.
        """
        space = asyncio.Semaphore(self.capacity)
        completed: asyncio.Queue[asyncio.Future[Outcome[T, U]] | None] = asyncio.Queue()
        live = set()
        stopping = False

        async def feed():
            try:
                source = aiter(jobs)
                while True:
                    await space.acquire()
                    try:
                        item = await anext(source)
                    except StopAsyncIteration:
                        return
                    if stopping:
                        return
                    future = await self.submit(item)
                    live.add(future)
                    future.add_done_callback(completed.put_nowait)
            finally:
                completed.put_nowait(None)

        feeder = asyncio.create_task(feed())
        finished = False
        try:
            while not finished or live:
                future = await completed.get()
                if future is None:
                    await feeder  # propagate input errors before accepting more work
                    finished = True
                else:
                    live.remove(future)
                    yield future.result()
                    space.release()
        finally:
            stopping = True
            feeder.cancel()
            for future in live:
                future.cancel()
            await asyncio.gather(feeder, return_exceptions=True)

    async def _invoke(self, job: Job[T]) -> U:
        try:
            return await self._operation(job)
        except asyncio.CancelledError as exc:
            # A worker can reuse one exception across jobs. Some event loops
            # return a different CancelledError at the task boundary. Detach
            # the original traceback here before it can retain the job frames
            # and propagate cancellation independently.
            BaseException.with_traceback(exc, None)
            raise asyncio.CancelledError() from None

    async def _attempt(self, entry: _Entry[T, U]) -> U:
        if entry.handle.cancelled():
            raise asyncio.CancelledError
        if self._timeout is None:
            return await self._invoke(entry.job)

        # wait_for can return a value or propagate Throttled if the operation
        # catches cancellation. Remember which deadline fired independently
        # of the cleanup outcome. The attempt owns its slot until it exits.
        expired = False
        deadline = _deadline(self._loop.time(), self._timeout)

        def expire():
            nonlocal expired, timer
            if self._loop.time() < deadline:  # Some timer loops wake slightly early.
                timer = self._loop.call_at(deadline, expire)
            else:
                expired = not entry.handle.cancelled() and entry.stop()

        timer = self._loop.call_at(deadline, expire)
        try:
            value = await self._invoke(entry.job)
        except (asyncio.CancelledError, Exception) as exc:
            if not expired:
                raise
            BaseException.with_traceback(exc, None)
        else:
            if not expired:
                return value
        finally:
            timer.cancel()
        raise asyncio.TimeoutError

    def _dispatch(self) -> None:
        while self._ready:
            available = self.controller.available_units()
            if not available:
                return
            key = self._ready.pop(available)
            if key is None:
                return
            entry = self._entries[key]
            if entry.handle.cancelled():
                self._drop(key)
                continue
            ticket = self.controller.acquire(entry.job.cost)
            if ticket is None:
                raise RuntimeError("controller was modified by another scheduler")
            entry.ticket = ticket
            if entry.attempts:
                self.stats.retries += 1
            else:
                entry.started = self._loop.time()
            entry.attempts += 1
            self.stats.attempts += 1
            self.stats.charged_units += entry.job.cost
            self.stats.peak_running = max(self.stats.peak_running, self.controller.in_flight)
            entry.task = self._loop.create_task(self._attempt(entry))

            def completed(_task, key=key):
                self._completed.append(key)
                self._wake.set()

            entry.task.add_done_callback(completed)

    def _drop(self, key: int) -> None:
        entry = self._entries.pop(key)
        entry.handle.notify = None
        if entry.handle.cancelled():
            self.stats.cancelled += 1
        self._slots.release()

    def _finish(self, key: int) -> None:
        entry = self._entries[key]
        task, ticket = entry.task, entry.ticket
        assert task is not None and ticket is not None
        value = error = None
        cooldown = None
        status = 200
        try:
            value = task.result()
        except asyncio.CancelledError as exc:
            BaseException.with_traceback(exc, None)
            entry.handle.cancel()
            status = 499
        except Throttled as exc:
            status, error = 429, exc
            self.stats.throttled += 1
            # Positive backoff also prevents tight retries on a zero hint.
            try:
                backoff = min(self._cap, math.ldexp(self._base, entry.attempts - 1))
            except OverflowError:
                backoff = self._cap
            cooldown = max(backoff, exc.retry_after or 0.0)
        except Exception as exc:
            status, error = 500, exc
        # Measurement is local bookkeeping after success. A broken measurement
        # never repeats completed work or refunds any of its reserved units.
        actual = None
        if status == 200 and self._actual_cost is not None:
            try:
                measured = self._actual_cost(entry.job, cast(U, value))
                if type(measured) is not int or not 0 <= measured <= entry.job.cost:
                    raise ValueError("actual_cost must be an integer within the reservation")
                actual = measured
            except asyncio.CancelledError as exc:
                # A cancelled measurement future must not cancel the scheduler.
                BaseException.with_traceback(exc, None)
                status, value, error = 500, None, RuntimeError("actual_cost was cancelled")
            except Exception as exc:
                status, value, error = 500, None, exc
        # A caught exception's traceback contains this frame and the pool.
        # Avoid retaining every earlier job when an operation reuses an error.
        if error is not None:
            BaseException.with_traceback(error, None)
        self.controller.finish(ticket, status=status, retry_after=cooldown, actual=actual)
        entry.ticket = entry.task = None
        now = self._loop.time()
        if not entry.handle.done():
            if cooldown is not None and entry.attempts < self.max_attempts:
                heapq.heappush(self._delayed, (_deadline(now, cooldown), key))
                return
            if error is None:
                self.stats.succeeded += 1
            else:
                self.stats.failed += 1
            entry.handle.set_result(Outcome(
                entry.job, value, error, entry.attempts, entry.submitted, entry.started, now
            ))
        self._drop(key)

    def _process(self) -> float:
        while self._cancel:
            key = self._cancel.popleft()
            entry = self._entries.get(key)
            if entry is None:
                continue
            if entry.task is not None:
                entry.stop()
            else:
                self._drop(key)
        while self._completed:
            self._finish(self._completed.popleft())
        # Lazy deletion on cancellation. Rebuild occasionally to cap stale timers.
        if len(self._delayed) > 2 * self.capacity:
            self._delayed = [pair for pair in self._delayed if pair[1] in self._entries]
            heapq.heapify(self._delayed)
        now = self._loop.time()
        while self._delayed:
            due, key = self._delayed[0]
            entry = self._entries.get(key)
            if entry is not None and due > now:
                break
            heapq.heappop(self._delayed)
            if entry is not None:
                self._ready.add(key, entry.job.tenant, entry.job.cost)
        self._dispatch()
        delay = math.inf
        if self._ready and self.controller.in_flight < self.controller.limit:
            cost = self._ready.needed()
            if cost is not None:
                delay = self.controller.delay(cost)
        if self._delayed:
            delay = min(delay, max(0.0, self._delayed[0][0] - self._loop.time()))
        return delay

    async def _drive(self) -> None:
        try:
            while not self._closing or self._entries:
                self._wake.clear()
                delay = self._process()
                if self._closing and not self._entries:
                    break
                if math.isinf(delay):
                    await self._wake.wait()
                elif delay <= 0:
                    await asyncio.sleep(0)
                else:
                    timer = self._loop.call_later(delay, self._wake.set)
                    try:
                        await self._wake.wait()
                    finally:
                        timer.cancel()
        finally:
            # Unexpected scheduler failures must not strand workers or submitters.
            self._closing = True
            self._cancel_all()
            tasks = [e.task for e in self._entries.values() if e.task is not None]
            for entry in self._entries.values():
                entry.stop()
            if tasks:
                await asyncio.gather(*tasks, return_exceptions=True)
            for key, entry in list(self._entries.items()):
                if entry.ticket is not None:
                    self.controller.finish(entry.ticket, status=499)
                self._drop(key)
