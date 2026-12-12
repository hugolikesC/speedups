"""Bounded async execution of an immutable dependency plan.

A worker receives a job name and the values of its direct dependencies.
Only admitted jobs occupy asyncio tasks.
"""
from __future__ import annotations

import asyncio
import heapq
import math
from collections import deque
from collections.abc import Awaitable, Callable, Iterable, Mapping
from dataclasses import dataclass
from time import perf_counter
from types import MappingProxyType
from typing import Any

if __package__:
    from .planning import Plan
else:
    from planning import Plan

Worker = Callable[[str, Mapping[str, Any]], Awaitable[Any]]
POLICIES = ("serial", "levels", "fifo", "critical", "depth")
_EMPTY = MappingProxyType({})


@dataclass(frozen=True, slots=True)
class Report:
    """Node outcomes and execution times, in seconds relative to run start."""

    values: Mapping[str, Any]
    errors: Mapping[str, Exception]
    states: Mapping[str, str]
    order: tuple[str, ...]
    spans: Mapping[str, tuple[float, float]]
    peak: int
    elapsed: float
    result_names: tuple[str, ...]

    def results(self, names: Iterable[str] | None = None) -> tuple[Any, ...]:
        """Recover configured outputs or an explicit sequence, including repeats.

        A missing or unsuccessful node raises KeyError. For a partial report
        use values and states to handle failures explicitly.
        """
        if isinstance(names, (str, bytes)):
            raise TypeError("supply an iterable of job names")
        return tuple(self.values[key] for key in (self.result_names if names is None else names))

    @property
    def ok(self) -> bool:
        return all(state == "succeeded" for state in self.states.values())


class _Run:
    def __init__(
        self,
        plan: Plan,
        worker: Worker,
        limit: int,
        policy: str,
        timeout: float | None,
        fail_fast: bool,
        targets: tuple[str, ...] | None,
        cancel_unused: bool,
        keep_intermediates: bool,
        start: float,
    ) -> None:
        self.plan = plan
        self.worker = worker
        self.limit = 1 if policy == "serial" else limit
        self.policy = policy
        self.timeout = timeout
        self.fail_fast = fail_fast
        self.start = start
        self.cancel_unused = cancel_unused and targets is not None
        self.keep_intermediates = keep_intermediates
        if keep_intermediates:
            self.result_names = tuple(plan.nodes)
        elif targets is not None:
            self.result_names = targets
        else:
            self.result_names = plan.sinks
        self.values: dict[str, Any] = {}
        self.states: dict[str, str] = {}
        self.errors: dict[str, Exception] = {}
        self.spans: dict[str, tuple[float, float]] = {}
        self.order: list[str] = []
        self.peak = 0
        self.running: dict[str, asyncio.Task] = {}
        self.interrupts: dict[asyncio.Task, str] = {}
        self.finished: dict[str, None] = {}
        self.changed = asyncio.Event()
        self.queue: deque[str] = deque()
        self.heap: list[tuple[float, int, str]] = []
        self.levels = iter(plan.levels)
        self.remaining: dict[str, int] = {}
        # A requested output has an extra permanent consumer. A real edge
        # is spent when a worker copies its inputs or loses permission to run.
        self.consumers: dict[str, int] = {}
        if self.cancel_unused or not keep_intermediates:
            wanted = set(targets if targets is not None else self.result_names)
            self.consumers = {
                name: len(plan.children[name]) + int(name in wanted)
                for name in plan.nodes
            }
        if policy == "serial":
            self.queue.extend(plan.order)
        elif policy != "levels":
            self.remaining = {name: len(node.deps) for name, node in plan.nodes.items()}
            roots = (name for name, count in self.remaining.items() if not count)
            if policy == "critical":
                self.heap = [self._rank(name) for name in roots]
                heapq.heapify(self.heap)
            else:
                self.queue.extend(roots)

    def _rank(self, name: str) -> tuple[float, int, str]:
        return -self.plan.downstream[name], self.plan.rank[name], name

    def _ready(self, name: str) -> None:
        if self.policy == "critical":
            heapq.heappush(self.heap, self._rank(name))
        elif self.policy == "depth":
            self.queue.appendleft(name)
        else:
            self.queue.append(name)

    def _next(self) -> str | None:
        while True:
            if self.heap:
                name = heapq.heappop(self.heap)[2]
            elif self.queue:
                name = self.queue.popleft()
            elif self.policy == "levels" and not self.running:
                layer = next(self.levels, None)
                if layer is None:
                    return None
                # A work-conserving queue inside each barrier. In particular,
                # a long job never forces its same-level peers into batches.
                self.queue.extend(sorted(layer, key=self._rank))
                continue
            else:
                return None
            if name not in self.states:
                return name

    def _cancel(self, task: asyncio.Task, reason: str) -> None:
        # Pruning, timeout and parent cancellation may overlap while a
        # coroutine is yielding in its finally block. Interrupt it once.
        if not task.done() and task not in self.interrupts:
            self.interrupts[task] = reason
            task.cancel()

    async def _cancel_and_join(self) -> None:
        if not self.running:
            return
        for task in self.running.values():
            self._cancel(task, "abort")
        cleanup = asyncio.gather(*self.running.values(), return_exceptions=True)
        interrupted = False
        while not cleanup.done():
            try:
                await asyncio.shield(cleanup)
            except asyncio.CancelledError:
                interrupted = True
        if interrupted:
            # A saved cancellation traceback would otherwise retain both
            # the last task and all results collected while draining.
            del task, cleanup
            raise asyncio.CancelledError

    def _spent(self, parent: str) -> bool:
        self.consumers[parent] -= 1
        if self.consumers[parent]:
            return False
        if not self.keep_intermediates:
            self.values.pop(parent, None)
        return True

    async def _invoke(self, name: str) -> Any:
        deps = self.plan.nodes[name].deps
        inputs = MappingProxyType({d: self.values[d] for d in deps}) if deps else _EMPTY
        if not self.keep_intermediates:
            for parent in inputs:
                self._spent(parent)
        start = perf_counter() - self.start
        timer = None
        if self.timeout is not None:
            task = asyncio.current_task()
            timer = asyncio.get_running_loop().call_later(
                self.timeout, self._cancel, task, "timeout"
            )
        try:
            value = await self.worker(name, inputs)
            if timer is not None and self.interrupts.get(task) == "timeout":
                del value  # The timeout traceback outlives this discarded result.
                raise asyncio.TimeoutError(f"job {name!r} exceeded its timeout")
            return value
        except asyncio.CancelledError as exc:
            if timer is not None and self.interrupts.get(task) == "timeout":
                raise asyncio.TimeoutError(f"job {name!r} exceeded its timeout") from exc
            raise
        finally:
            if timer is not None:
                timer.cancel()
            self.spans[name] = (start, perf_counter() - self.start)
            # Another callback may already have woken the dispatcher. Put
            # every finished worker in that batch before admitting new jobs.
            self.finished[name] = None

    def _signal(self, name: str) -> None:
        if name in self.running:
            # Also covers tasks cancelled before _invoke ever starts.
            self.finished[name] = None
            self.changed.set()

    def _fill(self) -> None:
        while len(self.running) < self.limit:
            name = self._next()
            if name is None:
                break
            self.order.append(name)
            task = asyncio.create_task(self._invoke(name))
            self.running[name] = task
            task.add_done_callback(lambda _, key=name: self._signal(key))
            if task.done():  # A custom task factory can start a worker eagerly.
                break
        self.peak = max(self.peak, len(self.running))

    def _block(self, name: str) -> None:
        # Mark the complete failed cone first. A shared ancestor outside
        # that cone is cancellable only once all its consumers have gone.
        blocked = []
        visit = list(self.plan.children[name])
        while visit:
            child = visit.pop()
            if child in self.states:
                continue
            self.states[child] = "blocked"
            blocked.append(child)
            visit.extend(self.plan.children[child])

        if not self.consumers:
            return
        while blocked:
            child = blocked.pop()
            for parent in self.plan.nodes[child].deps:
                if not self._spent(parent) or not self.cancel_unused or parent in self.states:
                    continue
                if parent in self.running:
                    self._cancel(self.running[parent], "pruned")
                else:
                    self.states[parent] = "cancelled"
                    blocked.append(parent)

    def _settle(self, name: str, *, stopping: bool = False) -> bool:
        task = self.running.pop(name)
        self.interrupts.pop(task, None)
        try:
            value = task.result()
            if self.keep_intermediates or self.consumers[name]:
                self.values[name] = value
        except asyncio.CancelledError:
            self.states[name] = "cancelled"
        except Exception as exc:
            self.states[name] = "failed"
            self.errors[name] = exc
        else:
            self.states[name] = "succeeded"
            if not stopping and self.policy in ("critical", "fifo", "depth"):
                children = self.plan.children[name]
                # Prepending in reverse leaves siblings in declaration order.
                for child in (reversed(children) if self.policy == "depth" else children):
                    if child in self.states:
                        continue
                    self.remaining[child] -= 1
                    if self.remaining[child] == 0:
                        self._ready(child)
            return True

        if not stopping and not self.fail_fast:
            self._block(name)
        return False

    async def execute(self) -> Report:
        try:
            while True:
                self._fill()
                if not self.running:
                    break
                await self.changed.wait()
                self.changed.clear()
                failed = False
                for name in self.finished:
                    if self.running[name].done() and not self._settle(name):
                        failed = True
                self.finished.clear()
                if self.fail_fast and failed:
                    await self._cancel_and_join()
                    for name in tuple(self.running):
                        self._settle(name, stopping=True)
                    for name in self.plan.nodes:
                        self.states.setdefault(name, "cancelled")
                    break
        except BaseException:
            try:
                await self._cancel_and_join()
            finally:
                # A propagated traceback can keep this executor alive. No
                # report will collect settled or still-unclaimed results.
                self.values.clear()
                self.errors.clear()
                self.running.clear()
                self.interrupts.clear()
            raise

        if len(self.states) != len(self.plan.nodes):
            raise RuntimeError("ready queue exhausted before all nodes settled")

        def ordered(data, wanted=None):
            return MappingProxyType({
                k: data[k] for k in self.plan.nodes if k in data and (wanted is None or k in wanted)
            })

        # A fail-fast stop can leave some inputs unclaimed.
        retained = None if self.keep_intermediates else set(self.result_names)
        report_values = ordered(self.values, retained)
        # A failed task's traceback can retain this executor. Drop inputs
        # left without consumers on fail-fast after copying the outputs.
        self.values.clear()
        return Report(
            report_values,
            ordered(self.errors),
            ordered(self.states),
            tuple(self.order),
            ordered(self.spans),
            self.peak,
            perf_counter() - self.start,
            self.result_names,
        )


async def run(
    plan: Plan,
    worker: Worker,
    *,
    limit: int = 4,
    policy: str = "critical",
    timeout: float | None = None,
    fail_fast: bool = False,
    targets: Iterable[str] | None = None,
    cancel_unused: bool = False,
    keep_intermediates: bool = True,
) -> Report:
    """Run jobs once each after all direct dependencies have succeeded.

    Inputs are a shallow, read-only mapping. Treat the returned values as
    immutable when sharing them among several consumers. A timeout applies
    to each admitted job individually. Cancelling run itself cancels and
    awaits all outstanding child tasks, then propagates CancelledError.

    With selected targets, cancel_unused also cancels work that loses its
    last path to a requested output because a join became impossible.
    With keep_intermediates=False the report retains only target values
    (or sinks when targets are absent). The scheduler drops its own input
    references as soon as the last consumer has taken them.
    """
    start = perf_counter()
    if type(limit) is not int or limit < 1:
        raise ValueError("limit must be a positive integer")
    if policy not in POLICIES:
        raise ValueError("unknown execution policy")
    if timeout is not None:
        try:
            valid = type(timeout) in (float, int) and timeout > 0 and math.isfinite(timeout)
        except OverflowError:
            valid = False
        if not valid:
            raise ValueError("timeout must be finite and positive")
    if any(type(flag) is not bool for flag in (fail_fast, cancel_unused, keep_intermediates)):
        raise ValueError("fail_fast, cancel_unused and keep_intermediates must be booleans")
    if not callable(worker):
        raise TypeError("worker must be callable")
    selected = None
    if targets is not None:
        if isinstance(targets, (str, bytes)):
            raise ValueError("targets must be an iterable of names, not a string")
        selected = tuple(targets)
        plan = plan.for_targets(selected)
    return await _Run(
        plan, worker, limit, policy, timeout, fail_fast, selected,
        cancel_unused, keep_intermediates, start,
    ).execute()
