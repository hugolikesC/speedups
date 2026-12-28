"""Differential and structural tests for the four window jobs."""

from random import Random

import trial


def plain(value, depth=0):
    assert depth <= 12
    if type(value) is tuple:
        for child in value:
            plain(child, depth + 1)
    elif type(value) is int:
        assert value.bit_length() <= 256
    elif type(value) is str:
        assert value.isascii()
    else:
        assert type(value) in (bytes, bool, type(None))


def oracle(payload):
    op, sources, queries = payload
    out = []
    for k, a, b in queries:
        assert 0 <= k < len(sources) and 0 <= a <= b <= len(sources[k])
        data = sources[k]
        if op == "energy":
            total = sum(data[i] ** 2 for i in range(a, b))
        elif op == "sales":
            total = sum(data[i][0] * data[i][1] - data[i][2] for i in range(a, b))
        else:
            total = sum(data[i] == 10 for i in range(a, b))
        out.append(total)
    return tuple(out)


def verify(payload):
    expected = oracle(payload)
    for function in (trial.direct, trial.strong, trial.optimized):
        answer = function(payload)
        plain(answer)
        assert answer == expected and all(type(x) is int for x in answer)
    return answer, expected


def index_items(op, sources, queries):
    demand = sum(b - a for _, a, b in queries)
    n = sum(map(len, sources))
    if demand <= 2 * n:
        return demand
    if op != "breaks":
        return n
    pages = sum(len(source) // 512 for source in sources)
    covered = sum(max(0, b // 512 - (a + 511) // 512) for _, a, b in queries)
    return demand + 512 * (pages - covered)


def evidence(payload):
    op, sources, queries = payload
    scan = trial._scanner(op)
    spans = []

    def counted(data, a, b):
        spans.append(b - a)
        return scan(data, a, b)

    done = len(trial._rolling(sources, queries, counted))
    tail = index_items(op, sources, queries[done:])
    return (len(queries), sum(b - a for _, a, b in queries), index_items(*payload),
            done, len(spans), sum(spans), tail, sum(spans) + tail)


def stress(seed):
    draw = Random(seed).random
    for op, row in (("energy", (-9, 0, 2, 3, -1)),
                    ("sales", ((1, 10, 50), (2, 100, 0), (3, 7, 3))),
                    ("breaks", b"abc\n\n")):
        verify((op, (), ()))
        data = (row * 800,)
        verify((op, data, ((0, 0, 0), (0, 5, 5), (0, 0, 1))))
        # Cross both sides of page boundaries and the 32-item bypass.
        edges = (0, 1, 31, 32, 33, 511, 512, 513, 1023, 1024, 1025, len(data[0]))
        pairs = tuple((0, a, b) for a in edges for b in edges if a <= b)
        verify((op, data, pairs + pairs[::-1]))
        # Force fallback with enough remaining demand to construct an index.
        jumps = ((0, 0, 900), (0, 1200, 2210)) * 20
        assert len(trial._rolling(data, jumps, trial._scanner(op))) < len(jumps)
        verify((op, data, jumps))
        # Different inputs in the same slot, including resident and challenger hits.
        sources = tuple((row[k % len(row):] + row[:k % len(row)]) * (80 + k)
                        for k in range(65))
        order = (0, 32, 0, 64, 64, 32, 32, 0, 0)
        queries = tuple((k, 0, 139) for k in order)
        verify((op, sources, queries))
        mixed = []
        for _ in range(250):
            k = int(len(sources) * draw())
            n = len(sources[k])
            a, b = sorted((int((n + 1) * draw()), int((n + 1) * draw())))
            mixed.append((k, a, b))
        verify((op, sources, tuple(mixed)))


def main():
    labels = trial.label()
    assert type(labels) is tuple and len(labels) == len(set(labels)) == 4
    assert all(type(x) is str and x.isascii() and 0 < len(x) <= 80 for x in labels)
    saved = []
    print("seed case queries direct_items strong_items rolling_queries "
          "rolling_calls rolling_items tail_items optimized_items")
    for seed in (1, 2):
        jobs = trial.cases(seed)
        assert tuple(jobs) == ("first", "second", "third", "adverse")
        for name, job in jobs.items():
            plain(job)
            assert len(repr(job)) < 1 << 20
            saved.append(verify(job))
            print(seed, name, *evidence(job))
        assert jobs == trial.cases(seed)
        if seed == 1:
            prior = jobs
        else:
            assert all(jobs[name] != prior[name] for name in jobs)
        stress(seed)
    assert all(value == expected for value, expected in saved)
    print("All checks passed.")


if __name__ == "__main__":
    main()
