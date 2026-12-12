"""Timer-only asyncio harness for deterministic checks, independent of wall time.

The scheduler and operation coroutines are unchanged. The selector advances
logical time to each next timer deadline. Do not use this loop with file
descriptors, executors, cross-thread notifications, or clock reads other
than get_running_loop().time().
"""

from __future__ import annotations

import asyncio
import contextvars
import heapq
from itertools import count
import selectors
from collections.abc import Coroutine
from typing import Any, TypeVar

T = TypeVar("T")


class _TimerSelector(selectors.SelectSelector):
    """A priority queue of logical deadlines with FIFO ordering on ties."""

    def __init__(self, loop):
        super().__init__()
        self.loop = loop
        self.now = 0.0
        self.turns = 0
        self.sequence = count()
        self.heap = []

    def schedule(self, handle, callback, args, context):
        heapq.heappush(self.heap, (
            handle.when(), next(self.sequence), handle, callback, args, context
        ))

    @staticmethod
    def _invoke(handle, callback, args):
        # An earlier callback at this deadline could have cancelled this one.
        if not handle.cancelled():
            callback(*args)

    def select(self, timeout=None):
        self.turns += 1
        if self.turns > 1_000_000:
            raise RuntimeError("simulation turn bound exceeded")
        while self.heap and self.heap[0][2].cancelled():
            heapq.heappop(self.heap)
        if not self.heap and timeout is None:
            raise RuntimeError("simulation stalled with no ready work or timers")
        if timeout is None:
            self.now = max(self.now, self.heap[0][0])
        elif timeout > 0:
            until = self.now + timeout
            self.now = max(self.now, min(until, self.heap[0][0]) if self.heap else until)
        while self.heap and self.heap[0][0] <= self.now:
            _, _, handle, callback, args, ctx = heapq.heappop(self.heap)
            if not handle.cancelled():
                self.loop.call_soon(self._invoke, handle, callback, args, context=ctx)
        return []


class _TimerLoop(asyncio.SelectorEventLoop):
    def __init__(self):
        self.clock = _TimerSelector(self)
        super().__init__(self.clock)
        self.set_debug(False)

    def time(self):
        return self.clock.now

    def call_at(self, when, callback, *args, context=None):
        # Route timers through our own priority queue, independent of the
        # platform clock resolution and asyncio's unspecified timer tie order.
        if self.is_closed():
            raise RuntimeError("simulation loop already closed")
        if context is None:
            context = contextvars.copy_context()
        handle = asyncio.TimerHandle(when, callback, args, self, context)
        self.clock.schedule(handle, callback, args, context)
        return handle

    def close(self):
        self.clock.heap.clear()
        self.clock.loop = None
        super().close()


def simulate(work: Coroutine[Any, Any, T]) -> T:
    """Run one finite workload from synchronous code and reject leaked tasks."""
    loop = _TimerLoop()
    try:
        result = loop.run_until_complete(work)
        if asyncio.all_tasks(loop):
            raise RuntimeError("simulation left unfinished tasks")
        return result
    finally:
        pending = asyncio.all_tasks(loop)
        for task in pending:
            task.cancel()
        if pending:
            loop.run_until_complete(asyncio.gather(*pending, return_exceptions=True))
        loop.run_until_complete(loop.shutdown_asyncgens())
        loop.close()
