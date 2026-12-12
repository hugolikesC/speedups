"""Compare full subplans on a package build graph. Then time small executions."""
import asyncio
from itertools import filterfalse
from random import Random
from statistics import median
from time import perf_counter_ns
from types import MappingProxyType

if __package__:
    from .bench import trial
    from .fixtures import Fixture
    from .planning import Node, Plan, _names, build_plan
    from .selection import scan_reuse
else:
    from bench import trial
    from fixtures import Fixture
    from planning import Node, Plan, _names, build_plan
    from selection import scan_reuse


def _request(plan, targets):
    wanted = set()
    for name in _names(targets, "targets"):
        if name not in plan.nodes:
            raise ValueError(f"unknown target {name!r}")
        wanted.add(name)
    if len(wanted) >= len(plan.sinks) and all(s in wanted for s in plan.sinks):
        return None  # The whole graph can be reused.
    return wanted


def _freeze(plan, nodes, children, scores):
    """Only for the current Plan layout and a validated, ancestor-closed subset."""
    kept = nodes.__contains__
    levels = tuple(filter(None, (tuple(filter(kept, row)) for row in plan.levels)))
    path = []
    if levels:
        path.append(max(levels[0], key=scores.__getitem__))
        while children[path[-1]]:
            path.append(max(children[path[-1]], key=scores.__getitem__))

    result = object.__new__(Plan)
    fields = dict(
        nodes=MappingProxyType(nodes), children=MappingProxyType(children),
        downstream=MappingProxyType(scores), levels=levels,
        rank=MappingProxyType(dict(zip(nodes, range(len(nodes))))),
        order=tuple(filter(kept, plan.order)),
        sinks=tuple(filterfalse(children.__getitem__, nodes)),
        critical_path=tuple(path), critical_duration=scores[path[0]] if path else 0.0,
    )
    for key, value in fields.items():
        object.__setattr__(result, key, value)
    return result


def _select(plan, targets, incremental):
    wanted = _request(plan, targets)
    if wanted is None:
        return plan
    nodes = plan.nodes.copy()
    children = plan.children.copy()
    scores = plan.downstream.copy()
    dirty = set(plan.sinks) - wanted if incremental else None
    kept, lookup = nodes.__contains__, scores.__getitem__
    for name in reversed(plan.order):
        if dirty is not None and name not in dirty:
            continue
        node = nodes[name]
        live = children[name]
        if len(live) > 1:
            live = tuple(filter(kept, live))
        elif live and live[0] not in nodes:
            live = ()
        if live or name in wanted:
            children[name] = live
            score = node.duration
            if live:
                score += scores[live[0]] if len(live) == 1 else max(map(lookup, live))
            # Propagate zero ties to preserve signed zero. Rebuild the path on all ties.
            if dirty is not None and score and score == scores[name]:
                continue
            scores[name] = score
        else:
            del nodes[name], children[name], scores[name]
        if dirty is not None:
            dirty.update(node.deps)
    return _freeze(plan, nodes, children, scores)


def project(plan, targets):
    """Trust the topology. Reconsider every job in one reverse pass."""
    return _select(plan, targets, False)


def trim(plan, targets):
    """Start at omitted sinks. Propagate deletions and changed priorities."""
    return _select(plan, targets, True)


def packages(count):
    """Package tests and platform archives share a schema and toolchains."""
    nodes = [Node("source"), Node("schema", ("source",), 3)]
    platforms = ("arm", "x86", "wasm")
    nodes.extend(Node(p, duration=4) for p in platforms)
    for i in range(count):
        src, check = f"src/{i}", f"test/{i}"
        nodes.extend((Node(src, ("source", "schema")), Node(check, (src,), 2 + i % 6)))
        for p in platforms:
            obj = f"{p}/{i}"
            nodes.extend((Node(obj, (src, p), 2 + i % 5),
                          Node("link/" + obj, (obj,)),
                          Node("pack/" + obj, ("link/" + obj, check), 1 + i % 3)))
    return nodes


def verify(parent, actual, expected):
    if actual != expected or (actual is parent) != (len(expected.nodes) == len(parent.nodes)):
        raise AssertionError("plan contents or full reuse changed")
    for field in ("nodes", "rank", "children", "downstream"):
        if tuple(getattr(actual, field)) != tuple(getattr(expected, field)):
            raise AssertionError(f"{field} lost declaration order")


def check(rng):
    for size in range(50):
        names = list(map(str, range(size)))
        nodes = [Node(n, tuple(p for p in names[:i] if rng.random() < .12),
                      rng.choice([0, .25, 1, 3])) for i, n in enumerate(names)]
        rng.shuffle(nodes)
        plan = build_plan(nodes)
        for query in ([], plan.sinks, plan.sinks[::2], rng.choices(names, k=size // 3)):
            needed = set(query)
            for name in reversed(plan.order):
                if name in needed:
                    needed.update(plan.nodes[name].deps)
            expected = build_plan(n for n in nodes if n.name in needed)
            for method in (project, trim):
                verify(plan, method(plan, iter(query)), expected)


def measure(nodes, queries, select, expected):
    start = perf_counter_ns()
    plan = build_plan(nodes)
    ready = perf_counter_ns()
    results = [select(plan, q) for q in queries]
    end = perf_counter_ns()
    for result, reference in zip(results, expected):
        verify(plan, result, reference)
    return (ready - start) / 1e6, (end - ready) / 1e6, (end - start) / 1e6


def batches(rng):
    nodes = packages(96)
    rng.shuffle(nodes)
    sinks = build_plan(nodes).sinks
    for count in (280, 144, 4, 288):
        yield "build", nodes, [tuple(rng.sample(sinks, count)) for _ in range(8)]

    # Same numbers of jobs and sinks. One output needs a 774-step chain.
    short = [f"check{i}" for i in range(287)]
    nodes = [Node(str(i), (str(i-1),) if i else ()) for i in range(774)]
    nodes.extend(map(Node, short))
    rng.shuffle(nodes)
    yield "skip", nodes, [tuple(rng.sample(short, 280)) for _ in range(8)]
    yield "chain", nodes, [(*rng.sample(short, 3), "773") for _ in range(8)]


def selections(rng):
    methods = [scan_reuse, Plan.for_targets, project, trim]
    print("1,061 jobs, 288 outputs, 8 selections per batch")
    print("graph  outputs   jobs   method        setup    warm batch    total")
    for label, nodes, queries in batches(rng):
        plan = build_plan(nodes)
        expected = [plan.for_targets(q) for q in queries]
        jobs = median(len(p.nodes) for p in expected)
        samples = {fn: [] for fn in methods}
        for _ in range(5):
            for fn in rng.sample(methods, len(methods)):
                samples[fn].append(measure(nodes, queries, fn, expected))
        for fn in methods:
            setup, warm, total = map(median, zip(*samples[fn]))
            print(f"{label:5} {len(queries[0]):8} {jobs:6g}   {fn.__name__:12}"
                  f" {setup:7.3f} {warm:12.3f} {total:9.3f}")


async def executions(rng):
    nodes = tuple(packages(2))
    print(f"{len(nodes)} jobs, 4 slots, execution including setup and ordered results")
    for ms in (0, 1):
        case = Fixture("build", nodes, {n.name: n.duration * ms / 1000 for n in nodes})
        expected = case.oracle()
        methods = ["direct", "levels", "fifo", "critical"]
        if not ms:
            methods.append("sync")
        samples = {key: [] for key in methods}
        for _ in range(5):
            for key in rng.sample(methods, len(methods)):
                if key == "sync":
                    start = perf_counter_ns()
                    values = tuple(case.oracle().values())
                    elapsed = (perf_counter_ns() - start) / 1e6
                    if values != tuple(expected.values()):
                        raise AssertionError("ordered digest mismatch")
                else:
                    elapsed = (await trial(case, expected, 4, key))["wall_ms"]
                samples[key].append(elapsed)
        print(f"{ms} ms/tick", *(f"{key} {median(v):.3f}" for key, v in samples.items()))


if __name__ == "__main__":
    print("Five shuffled rounds, median wall times in milliseconds")
    check(Random(541))
    selections(Random(742))
    asyncio.run(executions(Random(243)))
    print("All plans, orders, priorities, reuse checks and output digests matched.")
