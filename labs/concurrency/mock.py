"""Deterministic local I/O simulator for a single asyncio event loop.

Each admitted operation occupies a slot until it finishes or is cancelled.
The operation and cost charges expire on separate rolling windows measured
from admission. Cancellation and scripted throttling leave both charges in
place. A rejected operation consumes no charges or script entries.

For reproducible event timestamps, supply a monotonic clock and a matching
asynchronous sleep function. All limits and latency values use seconds for
time. The default clock is looked up inside the running event loop.
"""

from __future__ import annotations

import asyncio
import hashlib
import math
from bisect import bisect_left
from collections.abc import Awaitable, Callable, Mapping, Sequence
from dataclasses import dataclass
from operator import itemgetter

if __package__:
    from .limits import _deadline, _time_value
else:
    from limits import _deadline, _time_value


@dataclass(frozen=True, slots=True)
class MockResponse:
    """Modeled latency and relative retry delay are in seconds."""

    status: int
    job_id: str
    attempt: int
    cost: int
    retry_after: float | None
    latency: float
    result: bytes


@dataclass(frozen=True, slots=True)
class MockEvent:
    """Only start events record a charge. Counts reflect the completed event."""

    timestamp: float
    kind: str
    job_id: str
    attempt: int
    status: int | None
    reserved_units: int
    retry_after: float | None
    reason: str | None
    in_flight: int


def _positive(value: int, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(f"{name} must be a positive integer")
    return value


def _seconds(value: float, name: str, *, positive: bool = False) -> float:
    value = _time_value(name, value)
    if value < 0 or (positive and value == 0):
        bound = "positive" if positive else "nonnegative"
        raise ValueError(f"{name} must be finite and {bound}")
    return value


def _job_id(value: str) -> str:
    if not isinstance(value, str) or not value:
        raise ValueError("job_id must be a nonempty string")
    return value


def _remaining(now: float, deadline: float) -> float:
    # Subtracting first can round the next admission just below its deadline.
    wait = max(0.0, deadline - now)
    return math.nextafter(wait, math.inf) if now + wait < deadline else wait


class _Window:
    """Find the first expiry releasing enough capacity by cumulative charge."""

    def __init__(self, limit: int | None, seconds: float) -> None:
        self.limit = limit
        self.seconds = seconds
        self._entries: list[tuple[float, int]] = []
        self._first = self._expired = self._total = 0

    def wait(self, now: float, amount: int) -> float:
        if self.limit is None:
            return 0.0
        entries = self._entries
        while self._first < len(entries) and entries[self._first][0] <= now:
            self._expired = entries[self._first][1]
            self._first += 1
        if self._first >= 64 and 2 * self._first >= len(entries):
            del entries[:self._first]
            self._first = 0
        required = self._total + amount - self.limit
        if required <= self._expired:
            return 0.0
        # A single oversize operation has already been rejected by run().
        index = bisect_left(entries, required, lo=self._first, key=itemgetter(1))
        return _remaining(now, entries[index][0])

    def expiry(self, now: float) -> float | None:
        return None if self.limit is None else _deadline(now, self.seconds)

    def charge(self, end: float | None, amount: int) -> None:
        if end is not None:
            self._total += amount
            self._entries.append((end, self._total))


class MockDevice:
    """A bounded synthetic device performing an SHA-256 checksum.

    A job's first admitted calls follow its sequence in retry_after_by_job.
    Each entry returns 429 after the modeled latency, with that many seconds
    to wait from receipt. Later calls return 200 and the raw digest of payload.
    Capacity rejections are immediate 429s. A cost larger than the whole
    unit budget returns 413 with no retry delay. Failure results are b"".

    attempts includes immediate rejections. completed counts admitted calls
    returning a response, including scripted 429s. rejected counts only
    admission failures. reserved_units is cumulative over all admissions.
    """

    def __init__(
        self,
        *,
        operations_limit: int | None = None,
        units_limit: int | None = None,
        operation_window: float = 60.0,
        unit_window: float = 60.0,
        max_in_flight: int | None = None,
        latency: float = 0.01,
        latency_by_job: Mapping[str, float] | None = None,
        jitter: float = 0.0,
        seed: int = 0,
        retry_after_by_job: Mapping[str, Sequence[float]] | None = None,
        clock: Callable[[], float] | None = None,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    ) -> None:
        for name, value in (("operations_limit", operations_limit),
                            ("units_limit", units_limit),
                            ("max_in_flight", max_in_flight)):
            if value is not None:
                _positive(value, name)
        if isinstance(seed, bool) or not isinstance(seed, int):
            raise ValueError("seed must be an integer")
        if (clock is not None and not callable(clock)) or not callable(sleep):
            raise TypeError("clock and sleep must be callable")
        self._operations = _Window(
            operations_limit, _seconds(operation_window, "operation_window", positive=True)
        )
        self._units = _Window(
            units_limit, _seconds(unit_window, "unit_window", positive=True)
        )
        self._maximum = max_in_flight
        self._latency = _seconds(latency, "latency")
        self._latencies = {
            _job_id(job): _seconds(delay, "latency_by_job")
            for job, delay in (latency_by_job or {}).items()
        }
        self._jitter = _seconds(jitter, "jitter")
        longest = max(self._latency, max(self._latencies.values(), default=0))
        if not math.isfinite(longest + self._jitter):
            raise ValueError("latency plus jitter must be finite")
        self._seed = seed
        self._scripts: dict[str, tuple[float, ...]] = {}
        for job, delays in (retry_after_by_job or {}).items():
            if isinstance(delays, (str, bytes, bytearray)) or not isinstance(delays, Sequence):
                raise TypeError("retry delays must be a sequence of numbers")
            self._scripts[_job_id(job)] = tuple(
                _seconds(delay, "retry_after_by_job") for delay in delays
            )
        self._clock = clock
        self._last_time = -math.inf
        self._sleep = sleep
        self._ordinals: dict[str, int] = {}
        self._active: dict[tuple[str, int], float] = {}
        self.events: list[MockEvent] = []
        self.attempts: dict[str, int] = {}
        self.peak_in_flight = self.admitted = self.reserved_units = 0
        self.completed = self.cancelled = self.rejected = self.succeeded = 0
        self.failed = 0

    @property
    def in_flight(self) -> int:
        return len(self._active)

    def _now(self) -> float:
        if self._clock is None:
            return asyncio.get_running_loop().time()
        now = _time_value("clock", self._clock())
        if now < self._last_time:
            raise ValueError("clock must be finite and monotonic")
        self._last_time = now
        return self._last_time

    def _delay(self, job: str, ordinal: int) -> float:
        delay = self._latencies.get(job, self._latency)
        if self._jitter:
            # Interleavings between unrelated jobs cannot perturb this stream.
            key = f"{self._seed}/{ordinal}/{job}".encode("utf-8", "surrogatepass")
            sample = int.from_bytes(hashlib.blake2b(key, digest_size=8).digest(), "big")
            delay += self._jitter * ((sample >> 11) / 2**53)
        return delay

    async def run(
        self, job_id: str, *, cost: int = 1, payload: bytes = b""
    ) -> MockResponse:
        _job_id(job_id)
        _positive(cost, "cost")
        if not isinstance(payload, bytes):
            raise TypeError("payload must be bytes")
        now = self._now()
        attempt = self.attempts.get(job_id, 0) + 1

        # No await separates the checks and the reservations.
        limits: dict[str, float] = {}
        oversize = self._units.limit is not None and cost > self._units.limit
        if not oversize:
            for name, window, amount in (("operations", self._operations, 1),
                                         ("units", self._units, cost)):
                wait = window.wait(now, amount)
                if wait > 0:
                    limits[name] = wait
            if self._maximum is not None and self.in_flight >= self._maximum:
                limits["in_flight"] = _remaining(now, min(self._active.values()))
        if oversize or limits:
            self.attempts[job_id] = attempt
            status = 413 if oversize else 429
            delay = None if oversize else max(limits.values())
            reason = "oversize" if oversize else "+".join(limits)
            self.rejected += 1
            self.events.append(MockEvent(now, "reject", job_id, attempt, status, 0,
                                         delay, reason, self.in_flight))
            return MockResponse(status, job_id, attempt, cost, delay, 0.0, b"")

        ordinal = self._ordinals.get(job_id, 0)
        latency = self._delay(job_id, ordinal)
        script = self._scripts.get(job_id, ())
        retry_after = script[ordinal] if ordinal < len(script) else None
        # Check both windows before consuming a script entry or a charge.
        operation_end = self._operations.expiry(now)
        unit_end = self._units.expiry(now)
        if not math.isfinite(now + latency):
            raise ValueError("unrepresentable completion time")
        self.attempts[job_id] = attempt
        self._ordinals[job_id] = ordinal + 1
        self._operations.charge(operation_end, 1)
        self._units.charge(unit_end, cost)
        self.admitted += 1
        self.reserved_units += cost
        key = (job_id, attempt)
        self._active[key] = now + latency
        self.peak_in_flight = max(self.peak_in_flight, self.in_flight)
        self.events.append(MockEvent(now, "start", job_id, attempt, None, cost,
                                     None, None, self.in_flight))
        try:
            await self._sleep(latency)
            result = hashlib.sha256(payload).digest() if retry_after is None else b""
            finished = self._now()
        except BaseException as exc:
            del self._active[key]
            if isinstance(exc, asyncio.CancelledError):
                self.cancelled += 1
                kind = "cancel"
            else:
                self.failed += 1
                kind = "error"
            try:
                finished = self._now()
            except Exception:
                # Preserve the original error even if a test clock also failed.
                finished = self._last_time
            self.events.append(MockEvent(finished, kind, job_id, attempt, None, 0,
                                         None, None, self.in_flight))
            raise
        del self._active[key]
        self.completed += 1
        status = 429 if retry_after is not None else 200
        self.succeeded += int(status == 200)
        self.events.append(MockEvent(finished, "finish", job_id, attempt, status, 0,
                                     retry_after, "scripted" if status == 429 else None,
                                     self.in_flight))
        return MockResponse(status, job_id, attempt, cost, retry_after, latency, result)
