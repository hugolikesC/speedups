"""Replay both samples and exercise the saturation boundaries."""

from workload import _queue, cases, special


MAX_COUNT = (1 << 63) - 1


def reference(spec, request, *, huge=False):
    nexts, costs = spec
    q, runs = request
    total = 0
    for b, n in runs:
        steps = min(n, len(nexts)) if huge else n
        for _ in range(steps):
            total += costs[q][b]
            q = nexts[q][b]
        if steps < n:
            assert nexts[q][b] == q
            total += (n - steps) * costs[q][b]
    return q, total


def expect(engine, request, expected):
    answer = engine.apply(request)
    assert type(answer) is tuple and all(type(x) is int for x in answer)
    assert answer == expected, (request, answer, expected)
    return answer


def toy():
    spec = _queue(5, ((0, 0), (3, 0), (0, 3), (3, 1), (1, 3)))
    engine = special(spec)
    expect(engine, (3, ()), (3, 0))
    expect(engine, (5, ((1, 0), (2, 0))), (5, 0))
    expect(engine, (0, ((1, 3),)), (5, 13 + 31 * 4))
    expect(engine, (5, ((2, 3),)), (0, 2 + 2 * 4))
    expect(engine, (1, ((3, 2), (0, 3), (4, 2))), (1, 3 + 5 + 15 + 3 + 1))
    expect(engine, (4, ((0, MAX_COUNT),)), (4, 4 * MAX_COUNT))
    for start in range(6):
        for b in range(5):
            for c in range(5):
                for n in range(8):
                    req = (start, ((b, n), (c, 7 - n)))
                    expect(engine, req, reference(spec, req))


def sample(seed):
    data = cases(seed)
    assert data == cases(seed) and list(data) == ["queue-backlog"]
    spec, requests = data["queue-backlog"]
    nexts, costs = spec
    size, width = len(nexts), len(nexts[0])
    assert type(spec) is tuple and 2 <= size <= 96 and 1 <= width <= 16
    for rows, lo, hi in ((nexts, 0, size - 1), (costs, -10**9, 10**9)):
        assert type(rows) is tuple and len(rows) == size
        for row in rows:
            assert type(row) is tuple and len(row) == width
            assert all(type(x) is int and lo <= x <= hi for x in row)
    assert type(requests) is list and 64 <= len(requests) <= 100
    assert len({q for q, runs in requests}) > 1
    counts = []
    for q, runs in requests:
        assert type(q) is int and 0 <= q < size
        assert type(runs) is tuple and len(runs) <= 64
        for b, n in runs:
            assert type(b) is int and 0 <= b < width
            assert type(n) is int and 0 <= n <= MAX_COUNT
            counts.append(n)
    assert 0 in counts and 100_000 <= sum(counts) <= 1_000_000
    return spec, requests


def stress(spec, engine):
    size, width = len(spec[0]), len(spec[0][0])
    pattern = (1, 8, 0, 4, 5, 2, 7, 6) * 8
    long_runs = tuple((b, MAX_COUNT - i) for i, b in enumerate(pattern))
    for q in range(size):
        for b in range(width):
            for n in (0, 1, 2, size - 1, size, size + 1, MAX_COUNT):
                req = (q, ((b, n),))
                expect(engine, req, reference(spec, req, huge=True))
        req = (q, long_runs)
        expect(engine, req, reference(spec, req, huge=True))


def replay():
    a, ra = sample(1)
    b, rb = sample(2)
    assert a != b and [len(r) for _, r in ra] != [len(r) for _, r in rb]
    engines = [(a, ra, special(a)), (b, rb, special(b))]
    saved = []
    for i in range(max(len(ra), len(rb))):
        for spec, requests, engine in engines:
            if i < len(requests):
                req = requests[i]
                expected = reference(spec, req)
                saved.append((expect(engine, req, expected), expected))
    for spec, requests, engine in engines:
        stress(spec, engine)
        expect(engine, requests[0], reference(spec, requests[0]))
    return saved


if __name__ == "__main__":
    toy()
    retained = replay()
    assert all(answer == expected for answer, expected in retained)
    print("queue-backlog checks passed")
