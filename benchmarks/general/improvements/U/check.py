"""Compare complete replies. Supply only inspected, trusted Python modules."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import sys

from improved import improved


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def fixtures():
    big = (1 << 256) - 1
    limits = (big, 1, 0, 1, big - 1, 2, 3, 4, 5, 6, big)
    for kind in ("jobs", "wrap"):
        for data in ((), (1,), (big + 1, 1, 1, big, 3),
                     (4, 4, 4, 4), (5, 8, 3), (1.5, 2.5, 0.5)):
            yield kind, data, limits
        yield kind, (2, 3, 1), ()
        yield kind, (5, 2, 2), (4,) * 6
        yield kind, (1, 2, 3), (6, 7, 8, 6)
    yield "jobs", (5, 8, 3), (8, 12, 13, 7)
    yield "jobs", (9, 2, 3, 5, 40, 1), (13, 12, 11, 10, 8, 7, 22)
    yield "wrap", (9, 2, 3, 5, 40, 1), (8, 10, 7, 11, 12, 1, 0, 8)
    yield "hops", ((),), ()
    yield "hops", ((),), limits
    yield "hops", (((0, 0), (1, 4)), ()), (4,) * 5
    yield "hops", (
        ((0, 0), (1, 3), (1, 1), (2, 0), (4, big + 1), (5, big)),
        ((2, 3), (3, 2), (4, 3)), ((1, 0), (3, 2)), ((4, 2),),
        ((0, 1), (5, 4)), ((1, 2),), (),
    ), limits
    yield "hops", (((1, 3.5), (2, 5.5)), ((2, 4.25),), ()), (3, 5, 4, 3)
    # Cycle above the size where the rival changes strategy.
    yield "hops", tuple((((i + 1) % 67, i % 3), (i, 0)) for i in range(67)), limits
    # Every budget describes a different subset. Losing an early job can
    # replace the whole remaining answer in one step.
    yield "jobs", tuple(1 << i for i in reversed(range(8))), tuple(range(256))
    yield "wrap", (1,) * 144, tuple(range(144, 0, -1)) + tuple(range(1, 145))


def exhaustive():
    for size in range(5):
        for data in product((1, 2, 4), repeat=size):
            values = tuple(range(sum(data) + 2))
            limits = values[::2] + values[::-1] + values[1::2]
            for kind in ("jobs", "wrap"):
                yield kind, data, limits
    # All loop-free three-vertex digraphs with each link absent, free, or 2.
    for edges in product((None, 0, 2), repeat=6):
        it = iter(edges)
        graph = tuple(tuple((v, w) for v in range(3) if u != v
                            if (w := next(it)) is not None) for u in range(3))
        yield "hops", graph, (2, 1, 3, 0, 1)


def retained(result):
    """Count slots in distinct inner tuples still present in this reply."""
    return sum({id(item): len(item) for item in result}.values())


def suffix_work(old, limits, results):
    """Count the rebuilt entries after each first changed decision."""
    rebuilt = 0
    for _, new in sorted(dict(zip(limits, results)).items(), reverse=True):
        shared = 0
        for a, b in zip(old, new):
            if a != b:
                break
            shared += 1
        rebuilt += len(new) - shared
        old = new
    return rebuilt


def bucket_work(results):
    """The recent entry for a prefix hits exactly on a repeated plan."""
    last = {}
    appended = 0
    for plan in results:
        first = next((i for i, job in enumerate(plan) if i != job), len(plan))
        if last.get(first) != plan:
            appended += len(plan) - first
            last[first] = plan
    return appended


def edge_work(graph, results):
    # Each new finite hop count expands the vertex once, except in the
    # final possible round. The source is expanded at depth zero.
    return sum(len(row) * len({a[v] for a in results if 0 <= a[v] < len(graph) - 1})
               for v, row in enumerate(graph))


def compare_work(payload, results, compare):
    """Derive selected loop counts from full answers and algorithm structure."""
    kind, data, limits = payload
    if kind == "wrap":
        # The interval index has room for every answer in these checks.
        assert len(set(results)) <= 128
        print("  row-end searches", sum(map(len, set(results))),
              suffix_work((len(data),), limits, results))
    elif kind == "jobs":
        print("  suffix admissions", bucket_work(results),
              suffix_work(tuple(range(len(data))), limits, results))
    else:
        # Re-query this same graph at every threshold to account for the
        # rival's full envelope. Its larger-graph fallback does other work.
        assert len(data) <= 64
        cuts = tuple(sorted({0} | {d for row in data for _, d in row}))
        full = compare((kind, data, cuts))[0]
        print("  edge visits", edge_work(data, full), edge_work(data, results))


def examples(compare):
    p, m = 48, 24
    widths = (m + 1,) * p + (1,) * m
    limits = tuple(range(1, m + 1))
    rows = compare(("wrap", widths, limits))[-1]
    assert len(set(rows)) == m
    prior = sum(map(len, rows))
    rebuilt = suffix_work((len(widths),), limits, rows)
    assert prior - rebuilt == p * (m - 1)
    print("row-end searches, interval index and repair", prior, rebuilt)

    g = 7
    costs = ((m + 1) * g,) + (g,) * m
    limits = tuple(g * k + offset for offset in range(g) for k in range(m + 1))
    jobs = compare(("jobs", costs, limits))
    assert all(plan == tuple(range(1, q // g + 1)) for q, plan in zip(limits, jobs[-1]))
    assert bucket_work(jobs[-1]) == g * m * (m + 1) // 2
    assert suffix_work(tuple(range(m + 1)), limits, jobs[-1]) == m
    print("interleaved jobs, retained slots", *(retained(r) for r in jobs))

    n = 24
    graph = tuple(tuple((v, 2 * (v - u)) for v in range(u + 1, n)) for u in range(n))
    sparse = compare(("hops", graph, (0, 2 * n, 1, 2 * n + 1)))[-1]
    # Adverse case for pruning. Every possible edge threshold is requested.
    full = compare(("hops", graph, tuple(range(0, 2 * n, 2))))[-1]
    assert len(set(sparse)) == 2 and len(set(full)) == n
    assert edge_work(graph, sparse) == sum(map(len, graph))
    print("edge visits, all thresholds and sparse batch",
          edge_work(graph, full), edge_work(graph, sparse))


def main(original, rival):
    trial = load("reference", original)
    challenge = load("challenger", rival)
    methods = (trial.direct, trial.strong, trial.optimized, challenge.competitor, improved)
    print("retained inner tuple slots in order", *(f.__name__ for f in methods))
    print("derived loop counts in order", challenge.competitor.__name__, improved.__name__)
    count = requests = 0
    saved = []

    def compare(payload):
        nonlocal count, requests
        outputs = []
        for method in methods:
            reply = method(payload)
            if (type(reply) is not tuple or len(reply) != len(payload[2])
                    or any(type(a) is not tuple or any(type(i) is not int for i in a)
                           for a in reply)):
                raise AssertionError((method.__name__, "wrong types or length", payload, reply))
            if outputs and reply != outputs[0]:
                raise AssertionError((method.__name__, payload, outputs[0], reply))
            outputs.append(reply)
        count += 1
        requests += len(payload[2])
        return outputs

    for seed in (1, 2):
        streams = trial.cases(seed)
        assert set(streams) == {"first", "second", "third", "adverse"}
        for label, payload in streams.items():
            results = compare(payload)
            saved.append(results)
            print("seed", seed, label, "requests", len(payload[2]),
                  "limits", len(set(payload[2])), "distinct replies", len(set(results[0])),
                  "slots", *(retained(r) for r in results))
            compare_work(payload, results[0], compare)
            kind, data, limits = payload
            backwards = compare((kind, data, limits[::-1]))
            assert backwards[-1] == results[0][::-1]
            prefix = len(limits) // 2
            assert compare((kind, data, limits[:prefix]))[-1] == results[0][:prefix]

    for payload in fixtures():
        compare(payload)
    for payload in exhaustive():
        compare(payload)
    examples(compare)
    for results in saved:
        assert all(answer == results[0] for answer in results[1:])
    print("passed", count, "payloads and", requests, "requests per method")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Supply the original module and the rival module as two arguments.")
    main(*sys.argv[1:])
