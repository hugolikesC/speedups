"""Deterministic differential and boundary checks for engine.py."""

from random import Random

from engine import make

LIMIT = 2**63 - 1
COST = 10**9


def reference(spec, request):
    nexts, costs = spec
    s, runs = request
    total = 0
    for b, n in runs:
        if n <= 512:
            for _ in range(n):
                total += costs[s][b]
                s = nexts[s][b]
            continue
        # Square the transformation independently of any path structure.
        dest = [row[b] for row in nexts]
        weight = [row[b] for row in costs]
        while n:
            if n & 1:
                total += weight[s]
                s = dest[s]
            n >>= 1
            if n:
                weight = [w + weight[t] for w, t in zip(weight, dest)]
                dest = [dest[t] for t in dest]
    return s, total


def verify(engine, request, expected):
    result = engine.apply(request)
    assert type(result) is tuple and all(type(v) is int for v in result)
    assert result == expected, (request, result, expected)
    return result


def one_symbol(edges, weights):
    return tuple((v,) for v in edges), tuple((w,) for w in weights)


def small_graph():
    # Merging tails, several entry points on a negative cycle, a zero-sum
    # cycle and a positive fixed point.
    spec = one_symbol((1, 2, 3, 4, 2, 1, 5, 8, 7, 9, 3, 10),
                      (8, -2, 5, -16, 3, -7, 4, COST, -COST, COST, 6, -1))
    engine = make(spec)
    for s in range(12):
        verify(engine, (s, ()), (s, 0))
        for n in (*range(14), 2**62, LIMIT - 1, LIMIT):
            request = s, ((0, n),)
            verify(engine, request, reference(spec, request))


def branches():
    edges = [0] + list(range(259))
    starts = [259]
    for join in (63, 64, 65, 127, 128, 129, 191):
        edges.append(join)
        edges.extend(range(len(edges) - 1, len(edges) + 68))
        starts.append(len(edges) - 1)
    spec = one_symbol(edges, [i * (-1)**i for i in range(len(edges))])
    engine = make(spec)
    for s in starts + starts[::-1]:
        for n in range(2, 263):
            request = s, ((0, n),)
            verify(engine, request, reference(spec, request))


def large_graph():
    # Four table slots, five symbols. Rebuild the first after eviction.
    size = 4096
    nexts = tuple((max(s - 1, 0),) * 4 + ((s + 1) % size,) for s in range(size))
    weights = (COST, -COST, 0, 3, -7)
    engine = make((nexts, (weights,) * size))
    s = size - 1
    for b in (0, 1, 2, 3, 4, 0):
        for n in (2, 63, 64, 65, s - 1, s, s + 1, LIMIT):
            end = (s + n) % size if b == 4 else max(0, s - n)
            verify(engine, (s, ((b, n),)), (end, weights[b] * n))


def interleaved(seed):
    rng = Random(seed)

    def pick(n):
        return int(rng.random() * n)

    def matrix(bound, shift=0):
        return tuple(tuple(pick(bound) - shift for _ in range(256)) for _ in range(13))

    specs = [(matrix(13), matrix(2 * COST + 1, COST)) for _ in range(2)]
    engines = [make(spec) for spec in specs]
    saved = []
    for i in range(100):
        b = pick(256)
        runs = ((b, 0), (b, LIMIT), (b, 1), (255, LIMIT - pick(32)))
        runs += tuple((pick(256), pick(100)) for _ in range(pick(20)))
        request = pick(13), runs
        expected = reference(specs[i % 2], request)
        saved.append((verify(engines[i % 2], request, expected), expected))
    del engines
    for result, expected in saved:
        assert result == expected


def main():
    singleton = make((((0,),), ((-COST,),)))
    verify(singleton, (0, ((0, LIMIT), (0, 0), (0, LIMIT))), (0, -2 * LIMIT * COST))
    small_graph()
    branches()
    large_graph()
    for seed in (1, 2):
        interleaved(seed)
    print("All checks passed.")


if __name__ == "__main__":
    main()
