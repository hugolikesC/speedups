"""Selection from a reused plan, with a linear declaration-order scan as baseline.

Each of 128 independent outputs reduces eight mapped chunks in a binary tree.
Trees share an input and their declarations are interleaved. Both methods get
the same validated plan. Each timing includes finding ancestors and returning
a complete selected plan with updated scheduling priorities. No tasks run.
"""
from __future__ import annotations

import argparse
from statistics import median
from time import perf_counter_ns

if __package__:
    from .planning import Node, Plan, build_plan
else:
    from planning import Node, Plan, build_plan


def forest():
    nodes = [Node("input")]
    # Local heap indices 8..15 are maps, 1..7 are pairwise reductions.
    for index in range(15, 0, -1):
        for tree in range(128):
            deps = (("input",) if index >= 8 else
                    (f"{tree}/{2*index}", f"{tree}/{2*index+1}"))
            nodes.append(Node(f"{tree}/{index}", deps, 1 + (index + tree) % 5))
    return tuple(nodes), tuple(f"{tree}/1" for tree in range(128))


def scan(plan: Plan, targets: tuple[str, ...]) -> Plan:
    """Use known-valid targets, walk only ancestors, then restore input order."""
    stack = list(targets)
    needed = set()
    while stack:
        name = stack.pop()
        if name not in needed:
            needed.add(name)
            stack.extend(plan.nodes[name].deps)
    return build_plan(node for name, node in plan.nodes.items() if name in needed)


def timed(fn, *args):
    start = perf_counter_ns()
    value = fn(*args)
    return value, (perf_counter_ns() - start) / 1000


def compare(plan, targets, repeats):
    times = {scan: [], Plan.for_targets: []}
    for i in range(repeats):
        selected = {}
        for fn in (times if i % 2 == 0 else reversed(times)):
            selected[fn], elapsed = timed(fn, plan, targets)
            times[fn].append(elapsed)
        a, b = selected[scan], selected[Plan.for_targets]
        if len(a.nodes) != 1 + 15 * len(targets):
            raise AssertionError("wrong number of retained tasks")
        if a != b or tuple(a.nodes) != tuple(b.nodes):
            raise AssertionError("plan or declaration order changed")
    return len(a.nodes), median(times[scan]), median(times[Plan.for_targets])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repeats", type=int, default=7)
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error("repeats must be positive")
    (nodes, roots), creation = timed(forest)
    plan, planning = timed(build_plan, nodes)
    print(f"One-time setup for {len(nodes)} tasks in ms   "
          f"graph {creation/1000:.3f}   plan {planning/1000:.3f}")
    print(f"Median selection over {args.repeats} samples per method in microseconds")
    print("case          roots   tasks        scan  for_targets   ratio")
    for name, targets in (("sparse", roots[-1:]), ("one_eighth", roots[::8]),
                          ("all_but_one", roots[:-1]), ("all", roots)):
        count, old, new = compare(plan, targets, args.repeats)
        print(f"{name:12} {len(targets):6} {count:7} {old:11.1f} {new:12.1f} {old/new:7.2f}")
    print("Ratios divide scan time by for_targets time. Every selected plan matched.")


if __name__ == "__main__":
    main()
