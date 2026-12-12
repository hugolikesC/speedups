"""Validate a batch of jobs and plan its execution without invoking any jobs.

`plan` returns an immutable index graph. The index of a call is also its
response slot. Only explicitly pure, nonexclusive calls can overlap.
"""
from __future__ import annotations

from collections import deque
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from heapq import heapify, heappop, heappush

__all__ = ("Frontier", "Plan", "PlanError", "plan")


class PlanError(ValueError):
    """Invalid batch or inconsistent scheduling state."""


Indices = tuple[int, ...]


@dataclass(frozen=True, slots=True)
class Plan:
    """An immutable DAG in submission order.

    `parents` and `children` include ordering barriers. Only `explicit`
    encodes caller-requested dependencies, e.g. for propagating failures.
    `epochs[i]` counts effective barriers strictly before i.
    """

    ids: tuple[str, ...]
    parents: tuple[Indices, ...]
    children: tuple[Indices, ...]
    exclusive: tuple[bool, ...]
    epochs: Indices
    explicit: tuple[Indices, ...]
    topological: Indices

    def longest_paths(self, costs: tuple[int, ...]) -> tuple[int, ...]:
        """Return the cost of a longest path starting at each job, inclusive."""
        if (not isinstance(costs, tuple) or len(costs) != len(self.ids)
                or any(type(c) is not int or c <= 0 for c in costs)):
            raise PlanError("expected a tuple of positive integer costs, one per job")
        scores = list(costs)
        for i in reversed(self.topological):
            if self.children[i]:
                scores[i] += max(scores[j] for j in self.children[i])
        return tuple(scores)

    def frontier(self, costs: tuple[int, ...] | None = None) -> Frontier:
        """Create a new ready queue, optionally prioritizing long paths."""
        return Frontier(self, costs)

    def ready(self, completed: Iterable[int], running: Iterable[int] = ()) -> Indices:
        """Return every ready, unstarted index in input order.

        Completed jobs include failed and skipped jobs whose statuses are
        final. The dispatcher chooses what to do with failed dependencies.
        This snapshot method scans the graph. Use frontier() to avoid a full
        scan after each completion.
        """
        n = len(self.ids)

        def indices(items: Iterable[int]) -> set[int]:
            result = set()
            for i in items:
                if type(i) is not int or not 0 <= i < n:
                    raise PlanError("expected a valid call index")
                result.add(i)
            return result

        done = indices(completed)
        busy = indices(running)
        if done & busy:
            raise PlanError("a completed job cannot still be running")
        result = []
        for i, prior in enumerate(self.parents):
            if all(p in done for p in prior):
                if i not in done and i not in busy:
                    result.append(i)
            elif i in done or i in busy:
                raise PlanError(f"call {i} started before its prerequisites")
        return tuple(result)


class Frontier:
    """Single-owner ready queue. Workers report completions to that owner.

    Each edge is traversed once. Each index enters and leaves the heap once.
    The caller tracks success or failure and writes outcomes by job index.
    """

    __slots__ = ("_children", "_pending", "_heap", "_priority", "_running", "_left")

    def __init__(self, graph: Plan, costs: tuple[int, ...] | None = None) -> None:
        self._children = graph.children
        self._pending = [len(ps) for ps in graph.parents]
        self._priority = ((0,) * len(graph.ids) if costs is None else
                          tuple(-s for s in graph.longest_paths(costs)))
        self._heap = [(self._priority[i], i) for i, n in enumerate(self._pending) if not n]
        heapify(self._heap)
        self._running = 0
        self._left = len(graph.ids)

    @property
    def done(self) -> bool:
        return not self._left

    @property
    def running(self) -> int:
        return self._running

    @property
    def available(self) -> int:
        return len(self._heap)

    def take(self, limit: int | None = None) -> Indices:
        """Start up to limit jobs by decreasing path cost then increasing index."""
        if limit is None:
            limit = self.available
        if type(limit) is not int or limit < 0:
            raise PlanError("limit must be a nonnegative integer or None")
        jobs = []
        for _ in range(min(limit, self.available)):
            _, i = heappop(self._heap)
            self._pending[i] = -1  # running
            jobs.append(i)
        self._running += len(jobs)
        return tuple(jobs)

    def finish(self, i: int) -> None:
        """Finalize one running job and release any newly enabled children."""
        if (type(i) is not int or not 0 <= i < len(self._pending)
                or self._pending[i] != -1):
            raise PlanError("only a running job can finish")
        self._pending[i] = -2  # completed
        self._running -= 1
        self._left -= 1
        for child in self._children[i]:
            self._pending[child] -= 1
            if self._pending[child] == 0:
                heappush(self._heap, (self._priority[child], child))


def _identifier(value: object, position: int) -> str:
    if not isinstance(value, str) or not value.strip():
        raise PlanError(f"call {position} requires nonblank string IDs")
    return value


def plan(calls: list | tuple) -> Plan:
    """Validate all IDs, flags, dependencies and barriers before dispatch.

    Pass a list or tuple of mappings. Each requires a unique string 'id'.
    'depends_on' defaults to an empty sequence of string IDs. Flags 'pure'
    and 'exclusive' are booleans, both defaulting to False. Other fields
    are opaque. Forward dependencies are allowed if the combined graph
    remains acyclic.
    """
    if not isinstance(calls, (list, tuple)):
        raise PlanError("calls must be a list or tuple")

    pos: dict[str, int] = {}
    refs: list[tuple[str, ...]] = []
    barriers: list[bool] = []
    for i, call in enumerate(calls):
        if not isinstance(call, Mapping):
            raise PlanError(f"call {i} must be a mapping")
        name = _identifier(call.get("id"), i)
        if name in pos:
            raise PlanError(f"duplicate ID at calls {pos[name]} and {i}")
        pos[name] = i
        pure = call.get("pure", False)
        exclusive = call.get("exclusive", False)
        if type(pure) is not bool or type(exclusive) is not bool:
            raise PlanError(f"call {i} requires boolean flags")
        barriers.append(exclusive or not pure)
        deps = call.get("depends_on", ())
        if not isinstance(deps, (list, tuple)):
            raise PlanError(f"call {i} depends_on must be a list or tuple")
        names = tuple(_identifier(d, i) for d in deps)
        if len(set(names)) != len(names):
            raise PlanError(f"call {i} repeats a dependency")
        refs.append(names)

    parents: list[Indices] = []
    explicit: list[Indices] = []
    children: list[list[int]] = [[] for _ in refs]
    epochs: list[int] = []
    last = -1
    epoch = 0
    for i, names in enumerate(refs):
        try:
            requested = tuple(pos[d] for d in names)
        except KeyError:
            raise PlanError(f"call {i} has an unknown dependency") from None
        if i in requested:
            raise PlanError(f"call {i} depends on itself")
        explicit.append(requested)
        epochs.append(epoch)
        # Every pure job waits for the preceding barrier. A barrier waits
        # for the intervening pure jobs, or its immediate predecessor if
        # the region was empty. Never construct all cross-region pairs.
        if barriers[i] and i > last + 1:
            implicit = range(last + 1, i)
        elif last >= 0:
            implicit = (last,)
        else:
            implicit = ()
        prior = tuple(dict.fromkeys((*implicit, *requested)))
        parents.append(prior)
        for p in prior:
            children[p].append(i)
        if barriers[i]:
            last = i
            epoch += 1

    # Check even disconnected components and cycles induced only by
    # ordering barriers. No job is executed during this pass.
    pending = [len(row) for row in parents]
    queue = deque(i for i, n in enumerate(pending) if not n)
    order = []
    while queue:
        current = queue.popleft()
        order.append(current)
        for child in children[current]:
            pending[child] -= 1
            if not pending[child]:
                queue.append(child)
    if len(order) != len(refs):
        raise PlanError("cycle in dependencies or ordering barriers")

    return Plan(tuple(pos), tuple(parents), tuple(map(tuple, children)),
                tuple(barriers), tuple(epochs), tuple(explicit), tuple(order))
