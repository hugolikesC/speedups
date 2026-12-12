"""Deterministic local task scheduling fixtures. All times are milliseconds."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from math import isfinite
from threading import Lock
from time import sleep

__all__ = ("Request", "Result", "Stats", "MockTools", "workloads", "latency_ms",
           "expected", "sequential", "parallel")

_NAMES = ("lookup", "count", "render")
_DELAYS = (1, 2, 3, 5, 6, 8)


@dataclass(frozen=True, slots=True)
class Request:
    tool: str
    key: int

    def __post_init__(self):
        if type(self.tool) is not str or self.tool not in _NAMES:
            raise ValueError(f"tool must be one of {_NAMES}")
        if type(self.key) is not int or self.key < 0:
            raise ValueError("key must be a nonnegative integer")


@dataclass(frozen=True, slots=True)
class Result:
    tool: str
    key: int
    value: str


@dataclass(frozen=True, slots=True)
class Stats:
    calls: int
    peak_active: int
    tool_ms: float


def workloads() -> dict[str, tuple[Request, ...]]:
    """Equal requests are constructed independently to exercise value equality."""
    # Indices 0, 1 and 2 share an integer ID but require different outputs.
    def make(i):
        return Request(_NAMES[i % 3], i // 3)

    return {
        "unique": tuple(map(make, range(12))),
        "mixed": tuple(map(make, (8, 1, 2, 8, 0, 6, 1, 5, 2, 9, 6, 8, 0, 3, 7, 9))),
        "repeated": tuple(map(make, (5, 2, 4, 1) * 5)),
        "skewed": tuple(map(make, (1, 8, 12, 19, 5, 9, 3))),
        "empty": (),
    }


def latency_ms(request: Request) -> int:
    """Unscaled simulated latency for one request."""
    return _DELAYS[(request.key * 5 + 2 * _NAMES.index(request.tool)) % len(_DELAYS)]


def _result(request: Request) -> Result:
    n = request.key
    if request.tool == "lookup":
        value = f"row-{n:04d}"
    elif request.tool == "count":
        value = str((17 * n + 11) % 101)
    else:
        value = f"<row>{n}</row>"
    return Result(request.tool, n, value)


def expected(requests) -> tuple[Result, ...]:
    """Pure ordered results including duplicate logical requests."""
    return tuple(map(_result, requests))


class MockTools:
    """One fresh, thread-safe counter set per measured invocation."""

    def __init__(self, scale: float = 1.0):
        if type(scale) not in (int, float) or not isfinite(scale) or scale < 0:
            raise ValueError("scale must be a nonnegative finite number")
        self._scale = float(scale)
        self._lock = Lock()
        self._calls = self._active = self._peak = self._tool_ms = 0

    def _delay(self, ms):
        if self._scale and ms:
            sleep(self._scale * ms / 1000)

    def call(self, request: Request) -> Result:
        delay = latency_ms(request)
        with self._lock:
            self._calls += 1
            self._tool_ms += delay
            self._active += 1
            self._peak = max(self._peak, self._active)
        try:
            self._delay(delay)
            return _result(request)
        finally:
            with self._lock:
                self._active -= 1

    def stats(self) -> Stats:
        with self._lock:
            return Stats(self._calls, self._peak, self._scale * self._tool_ms)


def sequential(requests, tools: MockTools) -> tuple[Result, ...]:
    """Execute every call in order without deduplication."""
    return tuple(map(tools.call, requests))


def parallel(requests, tools: MockTools, workers: int = 4) -> tuple[Result, ...]:
    """Execute every call through a fresh bounded pool, without deduplication."""
    if type(workers) is not int or workers < 1:
        raise ValueError("workers must be a positive integer")
    items = tuple(requests)
    if not items:
        return ()
    with ThreadPoolExecutor(max_workers=workers) as pool:
        return tuple(pool.map(tools.call, items))
