"""Selection from a reused plan, with two linear declaration-order baselines.

Each of 128 independent outputs reduces eight mapped chunks in a binary tree.
Trees share an input and their declarations are interleaved. All methods get
the same validated plan. Each timing includes finding ancestors and returning
a complete selected plan with updated scheduling priorities. No tasks run.
The scan+reuse reference skips rebuilding if every task is retained.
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
            # Omitting the last reduction changes the shared input priority.
            duration = 24 if (tree, index) == (127, 1) else 1 + (index + tree) % 5
            nodes.append(Node(f"{tree}/{index}", deps, duration))
    return tuple(nodes), tuple(f"{tree}/1" for tree in range(128))


def scan(plan: Plan, targets: tuple[str, ...], *, reuse=False) -> Plan:
    """Use known-valid targets, walk only ancestors, then restore input order."""
    stack = list(targets)
    needed = set()
    while stack:
        name = stack.pop()
        if name not in needed:
            needed.add(name)
            stack.extend(plan.nodes[name].deps)
    if reuse and len(needed) == len(plan.nodes):
        return plan
    return build_plan(node for name, node in plan.nodes.items() if name in needed)


def scan_reuse(plan: Plan, targets: tuple[str, ...]) -> Plan:
    return scan(plan, targets, reuse=True)


def timed(fn, *args):
    start = perf_counter_ns()
    value = fn(*args)
    return value, (perf_counter_ns() - start) / 1000


def compare(plan, targets, repeats):
    # Independently propagate demand and priority outside the timed region.
    # A partial request can retain the longest branch, including on ties.
    if isinstance(targets, (str, bytes)):
        raise TypeError("supply an iterable of targets")
    targets = tuple(targets)
    wanted = set(targets)
    expected = {}
    for name in reversed(plan.order):
        scores = [expected[c] for c in plan.children[name] if c in expected]
        if scores or name in wanted:
            expected[name] = plan.nodes[name].duration
            if scores:
                expected[name] += max(scores)

    methods = (scan, scan_reuse, Plan.for_targets)
    times = {fn: [] for fn in methods}
    for i in range(repeats):
        selected = {}
        offset = i % len(methods)
        for fn in methods[offset:] + methods[:offset]:
            selected[fn], elapsed = timed(fn, plan, targets)
            times[fn].append(elapsed)
        reference = selected[scan]
        if reference.downstream != expected:
            raise AssertionError("wrong selection or downstream priorities")
        for candidate in (selected[scan_reuse], selected[Plan.for_targets]):
            if (candidate != reference or tuple(candidate.nodes) != tuple(reference.nodes)
                    or tuple(candidate.rank.items()) != tuple(reference.rank.items())):
                raise AssertionError("plan, declaration order or rank changed")
            if len(reference.nodes) == len(plan.nodes) and candidate is not plan:
                raise AssertionError("full selection missed reuse")
    return len(reference.nodes), *(median(times[fn]) for fn in methods)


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
    print("case          roots   tasks        scan   scan+reuse  for_targets   scan/new   reuse/new")
    for name, targets in (("sparse", roots[:1]), ("one_eighth", roots[::8]),
                          ("all_but_one", roots[:-1]), ("all", roots)):
        count, old, reused, new = compare(plan, targets, args.repeats)
        print(f"{name:12} {len(targets):6} {count:7} {old:11.1f} {reused:12.1f}"
              f" {new:12.1f} {old/new:10.2f} {reused/new:11.2f}")
    print("Ratios divide each reference time by for_targets time. Both scan+reuse and "
          "for_targets reuse a whole closure. All plans, ranks and declaration orders matched.")


if __name__ == "__main__":
    main()
