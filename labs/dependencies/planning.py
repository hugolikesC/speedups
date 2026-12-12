"""Immutable plans for scheduling asynchronous tasks with dependencies.

Each estimate is a nonnegative duration in a common unit. Downstream priorities
include the task itself and its longest remaining chain. The critical
duration is the earliest possible finish under those estimates with
unlimited workers and no scheduling overhead.
"""

from __future__ import annotations

import heapq
import math
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from types import MappingProxyType


def _name(value: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("node names must be nonempty strings")
    return value


def _names(values: Iterable[str], field_name: str) -> Iterable[str]:
    if isinstance(values, (str, bytes)):
        raise TypeError(f"{field_name} requires a collection of names instead of a bare string")
    return (_name(name) for name in values)


@dataclass(frozen=True, slots=True)
class Node:
    """A named task, its immediate prerequisites, and its estimated duration."""

    name: str
    deps: tuple[str, ...] = ()
    duration: float = 1.0

    def __post_init__(self) -> None:
        _name(self.name)
        deps = tuple(_names(self.deps, "deps"))
        if self.name in deps:
            raise ValueError(f"node {self.name!r} depends on itself")
        if len(set(deps)) != len(deps):
            raise ValueError(f"duplicate prerequisite of {self.name!r}")
        if isinstance(self.duration, bool) or not isinstance(self.duration, (float, int)):
            raise TypeError("duration must be an int or float")
        try:
            estimate = float(self.duration)
        except OverflowError as exc:
            raise ValueError("duration exceeds the finite float range") from exc
        if estimate < 0 or not math.isfinite(estimate):
            raise ValueError("duration must be finite and nonnegative")
        # Snapshot caller-owned collections before exposing a frozen object.
        object.__setattr__(self, "deps", deps)
        object.__setattr__(self, "duration", estimate)


def _cycle(nodes: Mapping[str, Node], remaining: Mapping[str, int]) -> str:
    """Each vertex left by Kahn's algorithm has a predecessor left too."""
    name = next(n for n in nodes if remaining[n])
    walk: list[str] = []
    index: dict[str, int] = {}
    while name not in index:
        index[name] = len(walk)
        walk.append(name)
        name = next(p for p in nodes[name].deps if remaining[p])
    # We followed edges backwards. Report only the cyclic portion, forwards.
    cycle = walk[index[name]:] + [name]
    return " -> ".join(reversed(cycle))


@dataclass(frozen=True, slots=True, init=False)
class Plan:
    """A validated graph with deterministic topology and timing summaries.

    Readiness ties in order and equal-length critical paths use the original
    node insertion order. Levels group nodes by longest source distance in
    edges. Their members also preserve insertion order. Independent tasks can
    begin as soon as their own prerequisites finish, without a level barrier.

    Construction takes O(E + V log V) time and O(E + V) space, where V is
    the number of tasks and E the number of dependency edges.
    """

    nodes: Mapping[str, Node] = field(hash=False)
    rank: Mapping[str, int] = field(hash=False, repr=False)
    sinks: tuple[str, ...]
    order: tuple[str, ...]
    levels: tuple[tuple[str, ...], ...]
    children: Mapping[str, tuple[str, ...]] = field(hash=False)
    downstream: Mapping[str, float] = field(hash=False)
    critical_path: tuple[str, ...]
    critical_duration: float

    def __init__(self, nodes: Iterable[Node]) -> None:
        if isinstance(nodes, (str, bytes)):
            raise TypeError("nodes must be an iterable of Node objects")
        by_name: dict[str, Node] = {}
        for node in nodes:
            if not isinstance(node, Node):
                raise TypeError("each task must be a Node")
            if node.name in by_name:
                raise ValueError(f"duplicate node {node.name!r}")
            by_name[node.name] = node

        names = tuple(by_name)
        rank = {name: i for i, name in enumerate(names)}
        children: dict[str, list[str]] = {name: [] for name in names}
        remaining = {}
        for name, node in by_name.items():
            remaining[name] = len(node.deps)
            for parent in node.deps:
                if parent not in by_name:
                    raise ValueError(f"unknown prerequisite {parent!r} of {name!r}")
                children[parent].append(name)

        roots = [name for name in names if not remaining[name]]
        ready = [rank[name] for name in roots]  # already in ascending order
        order: list[str] = []
        depth = dict.fromkeys(names, 0)
        while ready:
            name = names[heapq.heappop(ready)]
            order.append(name)
            for child in children[name]:
                depth[child] = max(depth[child], depth[name] + 1)
                remaining[child] -= 1
                if not remaining[child]:
                    heapq.heappush(ready, rank[child])
        if len(order) != len(names):
            raise ValueError("dependency cycle: " + _cycle(by_name, remaining))

        levels: list[list[str]] = [[] for _ in range(max(depth.values(), default=-1) + 1)]
        for name in names:
            levels[depth[name]].append(name)

        downstream: dict[str, float] = {}
        best_child: dict[str, str] = {}
        for name in reversed(order):
            duration = by_name[name].duration
            if children[name]:
                # max keeps the first equal key. Children are in insertion order.
                nxt = max(children[name], key=downstream.__getitem__)
                best_child[name] = nxt
                duration += downstream[nxt]
                if not math.isfinite(duration):
                    raise ValueError(f"downstream duration overflows at {name!r}")
            downstream[name] = duration

        path: list[str] = []
        if roots:
            path.append(max(roots, key=downstream.__getitem__))
            while path[-1] in best_child:
                path.append(best_child[path[-1]])

        object.__setattr__(self, "nodes", MappingProxyType(by_name))
        object.__setattr__(self, "rank", MappingProxyType(rank))
        object.__setattr__(self, "sinks", tuple(name for name in names if not children[name]))
        object.__setattr__(self, "order", tuple(order))
        object.__setattr__(self, "levels", tuple(tuple(group) for group in levels))
        object.__setattr__(self, "children", MappingProxyType(
            {name: tuple(children[name]) for name in names}
        ))
        object.__setattr__(self, "downstream", MappingProxyType(
            {name: downstream[name] for name in names}
        ))
        object.__setattr__(self, "critical_path", tuple(path))
        object.__setattr__(self, "critical_duration", downstream[path[0]] if path else 0.0)

    def for_targets(self, targets: Iterable[str]) -> Plan:
        """Keep selected outputs and exactly their transitive prerequisites.

        For t requested names, k retained tasks and e retained edges, expect
        O(t + e + k log(k+1)) time with ordinary dictionary lookups. A full
        closure takes O(t) time and reuses this immutable plan. A sparse
        closure sorts its own names by original rank. At 25% coverage or
        higher, a declaration scan costs at most 4k visits. Both partial
        paths rebuild priorities.
        """
        needed: set[str] = set()
        for name in _names(targets, "targets"):
            if name not in self.nodes:
                raise ValueError(f"unknown target {name!r}")
            needed.add(name)
        # Every node reaches a sink in a finite DAG. A sink can only enter
        # the closure as an explicit target, so this test is exact. Guard
        # the scan to inspect at most as many sinks as distinct targets.
        if len(needed) >= len(self.sinks) and all(s in needed for s in self.sinks):
            return self

        stack = list(needed)
        while stack:
            for parent in self.nodes[stack.pop()].deps:
                if parent not in needed:
                    needed.add(parent)
                    stack.append(parent)

        # A heuristic crossover bounds the dense scan while avoiding a
        # near-full rank sort. Both paths produce identical input order.
        if 4 * len(needed) >= len(self.nodes):
            return build_plan(node for name, node in self.nodes.items() if name in needed)
        selected = sorted(needed, key=self.rank.__getitem__)
        return build_plan(self.nodes[name] for name in selected)


def build_plan(nodes: Iterable[Node]) -> Plan:
    """Validate a finite collection of tasks, including forward references."""
    return Plan(nodes)
