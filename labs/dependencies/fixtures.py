"""Deterministic workload graphs and instrumented local asyncio.sleep tasks.

Node.duration is the scheduler's estimate. The worker uses a separate service
time table so an incorrect estimate cannot change the underlying workload.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import math
from dataclasses import dataclass
from types import MappingProxyType
from typing import Mapping

if __package__:
    from .planning import Node
else:
    from planning import Node


def payload(name: str, inputs: Mapping[str, str]) -> str:
    """Stable output sensitive to the task name and every dependency."""
    encoded = json.dumps([name, sorted(inputs.items())], separators=(",", ":"))
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class Fixture:
    name: str
    nodes: tuple[Node, ...]  # Written in topological order for the serial oracle.
    service: Mapping[str, float]  # Actual requested delays in seconds.

    def oracle(self) -> dict[str, str]:
        values = {}
        for node in self.nodes:
            values[node.name] = payload(node.name, {d: values[d] for d in node.deps})
        return values

    def path_time(self) -> float:
        """Longest unavoidable chain using the worker's actual delays."""
        end = {}
        for node in self.nodes:
            end[node.name] = self.service[node.name] + max(
                (end[d] for d in node.deps), default=0.0)
        return max(end.values())


class Worker:
    """One fresh worker per run. Track starts and completions separately."""

    def __init__(self, fixture: Fixture, limit: int):
        self.deps = {node.name: set(node.deps) for node in fixture.nodes}
        self.service = fixture.service
        self.limit = limit
        self.active = self.peak = 0
        self.started = set()
        self.finished = {}

    async def call(self, name: str, inputs: Mapping[str, str]) -> str:
        if self.active >= self.limit:
            raise RuntimeError("too many concurrent tasks")
        if name in self.started:
            raise RuntimeError(f"duplicate task {name}")
        if self.deps[name] != inputs.keys() or any(
                dep not in self.finished or self.finished[dep] != value
                for dep, value in inputs.items()):
            raise RuntimeError(f"incorrect or premature inputs for {name}")
        self.started.add(name)
        self.active += 1
        self.peak = max(self.peak, self.active)
        try:
            await asyncio.sleep(self.service[name])
            value = payload(name, inputs)
            self.finished[name] = value
            return value
        finally:
            self.active -= 1


class _Graph:
    def __init__(self, unit: float):
        self.unit = unit
        self.nodes = []
        self.service = {}

    def add(self, name, deps, ticks, *, estimate=None):
        seconds = ticks * self.unit
        prediction = seconds if estimate is None else estimate * self.unit
        self.nodes.append(Node(name, tuple(deps), prediction))
        self.service[name] = seconds
        return name

    def finish(self, name):
        return Fixture(name, tuple(self.nodes), MappingProxyType(self.service))


def _straggler(unit):
    graph = _Graph(unit)
    root = graph.add("root", (), 1)
    slow = graph.add("slow", (root,), 18)
    previous = root
    for i in range(4):
        previous = graph.add(f"step{i}", (previous,), 4)
    graph.add("sink", (slow, previous), 1)
    return graph.finish("straggler")


def _fanout(unit, *, chain_first, misleading=False):
    """Order twins keep both declaration and lexical order consistent."""
    graph = _Graph(unit)
    root = graph.add("root", (), 1)

    def chain():
        previous = root
        prefix = "a" if chain_first else "z"
        for i in range(5):
            previous = graph.add(f"{prefix}{i}", (previous,), 4,
                                 estimate=1 if misleading else None)
        return previous

    def leaves():
        return [graph.add(f"leaf{i:02}", (root,), 3,
                          estimate=8 if misleading else None)
                for i in range(12)]

    if chain_first:
        tail, fan = chain(), leaves()
    else:
        fan, tail = leaves(), chain()
    graph.add("sink", (*fan, tail), 1)
    if misleading:
        return graph.finish("bad_estimates")
    return graph.finish("chain_first" if chain_first else "chain_last")


def _barriers(unit):
    graph = _Graph(unit)
    root = graph.add("root", (), 1)
    first = [graph.add(f"map{i}", (root,), 3) for i in range(4)]
    second = [graph.add(f"reduce{i}", first, 2) for i in range(4)]
    graph.add("sink", second, 1)
    return graph.finish("all_to_all")


def _pipeline(unit):
    """Each short stage releases one slow branch before the final join."""
    graph = _Graph(unit)
    deps = ()
    sides = []
    for i in range(9):
        stage = graph.add(f"stage{i}", deps, 1)
        sides.append(graph.add(f"side{i}", (stage,), 12))
        deps = (stage,)
    graph.add("sink", sides, 1)
    return graph.finish("pipeline")


def fixtures(unit_ms: float = 4.0) -> tuple[Fixture, ...]:
    """Create six scaled workloads and a zero-delay overhead control."""
    unit = unit_ms / 1000
    if not math.isfinite(unit * 18) or unit <= 0:
        raise ValueError("unit_ms must give positive finite delays")
    control = _fanout(0.0, chain_first=False)
    return (
        _straggler(unit),
        _fanout(unit, chain_first=False),
        _fanout(unit, chain_first=True),
        _barriers(unit),
        _fanout(unit, chain_first=True, misleading=True),
        _pipeline(unit),
        Fixture("zero_delay", control.nodes, control.service),
    )
