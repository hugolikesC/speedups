"""Exact integer-tick comparison for small dependency graphs.

This independent model rescans all pending jobs at completion events. It
assumes successful, nonpreemptive work with no dispatch or timer overhead.
All jobs finishing at one event free their slots together. FIFO ties within
an event follow declaration order. An asynchronous run can break ties
differently, so actual wall-clock timings can depart from this reference.
"""

from __future__ import annotations

import argparse
from collections.abc import Mapping
from dataclasses import dataclass

if __package__:
    from .planning import Plan, build_plan
else:
    from planning import Plan, build_plan


POLICIES = ("serial", "levels", "fifo", "critical")


@dataclass(frozen=True, slots=True)
class Timeline:
    """Launch-ordered (start tick, finish tick, job) intervals, plus bounds."""

    spans: tuple[tuple[int, int, str], ...]
    makespan: int
    work: int
    chain: int
    capacity_bound: int

    @property
    def lower_bound(self) -> int:
        return max(self.capacity_bound, self.chain)


def schedule(
    plan: Plan, ticks: Mapping[str, int], limit: int = 4, policy: str = "critical",
) -> Timeline:
    """Schedule under estimated priorities, measuring with the actual tick table.

    The common lower bound uses the supplied limit even for the serial
    baseline. Every chain must run in sequence. At least one worker must
    carry at least ceil(total work / limit) integer ticks. Reaching both
    constraints' maximum certifies optimal makespan for this instance.
    """
    if type(limit) is not int or limit < 1:
        raise ValueError("limit must be a positive integer")
    if policy not in POLICIES:
        raise ValueError("unknown policy")
    if set(ticks) != set(plan.nodes):
        raise ValueError("supply one tick count per job")
    if any(type(t) is not int or t < 0 for t in ticks.values()):
        raise ValueError("tick counts must be nonnegative integers")

    earliest: dict[str, int] = {}
    for name in plan.order:
        start = max((earliest[p] for p in plan.nodes[name].deps), default=0)
        earliest[name] = start + ticks[name]
    work = sum(ticks.values())
    chain = max(earliest.values(), default=0)

    rank = {name: i for i, name in enumerate(plan.nodes)}
    depth = {name: i for i, group in enumerate(plan.levels) for name in group}
    slots = 1 if policy == "serial" else limit
    pending = set(plan.nodes)
    running: dict[str, int] = {}
    finished: set[str] = set()
    admitted: dict[str, int] = {}
    spans: list[tuple[int, int, str]] = []
    now = 0
    while pending:
        for name, end in tuple(running.items()):
            if end == now:
                finished.add(name)
                del running[name]
        layer = min(depth[name] for name in pending | running.keys()) if policy == "levels" else None
        choices = []
        for name in pending:
            if layer is not None and depth[name] != layer:
                continue
            if not finished.issuperset(plan.nodes[name].deps):
                continue
            if policy == "fifo":
                # Launch count increases between distinct admission batches,
                # including zero-duration jobs sharing the same timestamp.
                priority = admitted.setdefault(name, len(spans))
            elif policy == "serial":
                priority = 0
            else:
                priority = -plan.downstream[name]
            choices.append((priority, rank[name], name))
        choices.sort()
        for _, _, name in choices[:slots - len(running)]:
            pending.remove(name)
            end = now + ticks[name]
            running[name] = end
            spans.append((now, end, name))
        if not running:
            raise RuntimeError("no event can advance the supplied plan")
        now = min(running.values())

    return Timeline(tuple(spans), max(running.values(), default=0), work, chain,
                    (work + limit - 1) // limit)


def main() -> None:
    if __package__:
        from .fixtures import fixtures
    else:
        from fixtures import fixtures

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, default=4)
    cases = fixtures(unit_ms=1000)
    parser.add_argument("--witness", choices=[case.name for case in cases])
    args = parser.parse_args()
    if args.limit < 1:
        parser.error("--limit must be positive")
    print(f"Ideal integer ticks, limit {args.limit}, zero scheduling overhead")
    print("fixture          work chain bound   serial levels fifo critical")
    for case in cases:
        plan = build_plan(case.nodes)
        # With this fixture scale, one service second represents one tick.
        ticks = {name: int(value) for name, value in case.service.items()}
        if ticks != case.service:
            raise ValueError("fixture has fractional ticks")
        results = [schedule(plan, ticks, args.limit, p) for p in POLICIES]
        row = results[-1]
        print(f"{case.name:16}{row.work:5}{row.chain:6}{row.lower_bound:6}  "
              + "".join(f"{t.makespan:7}" for t in results))
        if case.name == args.witness:
            for policy, result in zip(POLICIES, results):
                print(f"  {policy:8}", *(f"{a}-{b}/{n}" for a, b, n in result.spans))


if __name__ == "__main__":
    main()
