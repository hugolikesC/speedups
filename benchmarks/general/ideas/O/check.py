"""Differential checks with separately observed callback traces."""

from random import Random

from experiment import Pipeline, examples, run


def _compress(sequence):
    return [x for i, x in enumerate(sequence) if not i or sequence[i - 1] != x]


def _trace(graph, observe, requests):
    """Walk every stage for every request, with no sharing at all."""
    sources = list(graph.initial)
    snapshots, answers = [], []
    inputs = [[] for _ in graph.stages]
    for patch in requests:
        for i, value in patch.items():
            sources[i] = value
        snapshots.append(tuple(sources))
        values = sources.copy()
        for trace, (fn, parents) in zip(inputs, graph.stages):
            args = tuple(values[j] for j in parents)
            trace.append(args)
            values.append(fn(*args))
        answers.append(tuple(values[j] for j in observe))
    return snapshots, inputs, answers


def verify(graph, observe, requests):
    saved = [patch.copy() for patch in requests]
    snapshots, inputs, answers = _trace(graph, observe, requests)
    changes, first = [], {}
    for i, snapshot in enumerate(snapshots):
        if not i or snapshots[i - 1] != snapshot:
            changes.append(i)
        first.setdefault(snapshot, i)
    dirty = [_compress(trace) for trace in inputs]
    distinct = [list(dict.fromkeys(trace)) for trace in inputs]
    expected = {
        "direct": [[a[i] for i in changes] for a in inputs],
        "snapshot": [[a[i] for i in first.values()] for a in inputs],
        "dirty": dirty, "memo": distinct, "replan": distinct, "batch": distinct,
    }
    metrics = {}
    for mode in ("direct", "snapshot", "dirty", "memo", "replan", "batch", "auto"):
        observed = []
        g = Pipeline(graph.initial)
        for fn, parents in graph.stages:
            log = []
            observed.append(log)

            def recorded(*args, original=fn, trace=log):
                trace.append(args)
                return original(*args)

            g.add(recorded, *parents)
        got, c = run(g, observe, requests, mode)
        assert got == answers and requests == saved, mode
        assert all(type(row) is tuple for row in got)
        assert c["output_refs"] == len(got)
        assert c["calls"] == sum(map(len, observed))
        chosen = mode
        if mode == "auto":
            chosen = "dirty" if c["declined"] else "batch"
        assert observed == expected[chosen], (mode, chosen)
        work = dirty if chosen == "memo" else observed
        assert c["arg_reads"] == sum(len(args) for log in work for args in log)
        metrics[mode] = c
    for key in ("joint_key_cells", "fold_codes", "binding_cells"):
        assert metrics["batch"][key] <= metrics["replan"][key]
    return metrics


def edge_cases():
    g = Pipeline((0, 1, "blue", b"A"))
    subtotal = g.add(lambda x, y: x + y, 0, 1)
    ticket = g.add(lambda x, s, b: (x, s, b), subtotal, 2, 3)
    args = (0, ticket, subtotal, 0)
    requests = [{}, {0: 1, 1: 0}, {0: 0, 1: 1}, {},
                {2: "amber", 3: b"B"}, {2: "blue", 3: b"A"}]
    assert [row[0] for row in run(g, args, requests)[0]] == [0, 1, 0, 0, 0, 0]
    verify(g, args, requests)
    verify(g, (), requests)
    verify(g, args, [])
    verify(g, args, [{0: 70}])
    verify(g, args, [{0: 9}, {}, {0: 9}])
    empty = Pipeline(())
    verify(empty, (), [{}, {}])
    slot = empty.add(lambda: None)
    verify(empty, (slot, slot), [{}, {}, {}])

    # Permuted arguments, duplicate positions and two unequal value
    # domains with exactly the same equality pattern.
    perm = Pipeline((0, 0, b"a", "units"))
    first = perm.add(lambda x, y: x - 2 * y, 0, 1)
    second = perm.add(lambda *x: x, 1, 3, 2, 0, 1)
    queue = [{}, {0: 1, 2: b"b"}, {1: 1}, {0: 0, 2: b"a"}, {1: 0}]
    comparison = verify(perm, (first, second), queue)
    metrics = comparison["batch"]
    assert metrics["join_probes"] == 2 and metrics["join_writes"] == 1
    assert metrics["joint_key_cells"] == 10
    assert comparison["replan"]["joint_key_cells"] == 20

    folds = Pipeline((0,))
    a = folds.add(lambda x: x % 2, 0)
    b = folds.add(lambda x: ("even", "odd")[x % 2], 0)
    metrics = verify(folds, (b, a), [{0: i} for i in range(257)])["batch"]
    assert metrics["fold_probes"] == 2 and metrics["fold_writes"] == 1

    # Identical schedules with different values and a non-injective stage.
    wide = Pipeline((0, b"", 0))
    a = wide.add(lambda x: x % 13, 0)
    b = wide.add(lambda s: len(s) % 13, 1)
    pair = wide.add(lambda *x: x, a, 2, b, a, 1)
    for n in (255, 256, 257, 300):
        queue = [{0: i, 1: b"q" * i, 2: i % 7} for i in range(n)]
        verify(wide, (pair, 0, 1), queue)
    verify(wide, (a, pair), [{}, {2: 7}, {2: 0}] + [{}] * 300)


def random_cases():
    # Include multiple writes in a single patch, unused sources, repeated
    # parents, many-to-one stages and zero-argument stages.
    for seed in (1, 2):
        rng = Random(seed)
        for _ in range(60):
            n = rng.randrange(1, 7)
            g = Pipeline(rng.randrange(4) for _ in range(n))
            for j in range(rng.randrange(1, 15)):
                mod = rng.randrange(1, 10)
                parents = [rng.randrange(n + j) for _ in range(rng.randrange(5))]
                g.add(lambda *x, m=mod: sum((i + 1) * v for i, v in enumerate(x)) % m,
                      *parents)
            k = n + len(g.stages)
            observe = tuple(range(k)) + (rng.randrange(k),)
            patches = [{i: rng.randrange(6) for i in range(n) if rng.random() < 0.3}
                       for _ in range(rng.randrange(2, 42))]
            verify(g, observe, patches)


def main():
    if not __debug__:
        raise RuntimeError("Run with assertions enabled.")
    edge_cases()
    random_cases()
    for name, case in examples():
        counts = verify(*case)
        if name in ("pairs", "unique"):
            assert counts["batch"]["calls"] == counts["direct"]["calls"]
        if name == "fold":
            assert counts["auto"]["calls"] > counts["batch"]["calls"]
        if name == "cabinets":
            assert counts["snapshot"]["snapshot_writes"] == 256
            assert counts["batch"]["calls"] == 112
        print(name, "passed")
    print("All rows and per-stage callback traces agree.")


if __name__ == "__main__":
    main()
