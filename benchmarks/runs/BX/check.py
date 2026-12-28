"""Bounded direct simulation and independent checks for very large runs."""

from workload import FORM, LINE, PAD, TEXT, WIDE, _spec, cases, special


def naive(spec, request):
    nexts, costs = spec
    state, runs = request
    total = 0
    for symbol, count in runs:
        for _ in range(count):
            total += costs[state][symbol]
            state = nexts[state][symbol]
    return state, total


def powered(spec, request):
    """Square the one-step maps, keeping costs for the intermediate states."""
    nexts, costs = spec
    state, runs = request
    total = 0
    for b, n in runs:
        step = [(row[b], cost[b]) for row, cost in zip(nexts, costs)]
        while n:
            if n & 1:
                state, charge = step[state]
                total += charge
            n >>= 1
            if n:
                step = [(step[t][0], c + step[t][1]) for t, c in step]
    return state, total


def validate(spec, requests):
    nexts, costs = spec
    size = len(nexts)
    assert 2 <= size <= 96 and len(costs) == size
    for table, lo, hi in ((nexts, 0, size - 1), (costs, -10**9, 10**9)):
        assert type(table) is tuple
        for row in table:
            assert type(row) is tuple and len(row) == 5
            assert all(type(x) is int and lo <= x <= hi for x in row)
    assert type(requests) is list and 64 <= len(requests) <= 100
    assert len({s for s, _ in requests}) > 1
    steps = 0
    zero = False
    for start, runs in requests:
        assert type(start) is int and 0 <= start < size
        assert type(runs) is tuple and len(runs) <= 64
        for b, n in runs:
            assert type(b) is int and 0 <= b < 5
            assert type(n) is int and 0 <= n < 2**63
            steps += n
            zero |= n == 0
    assert zero and 100_000 <= steps <= 1_000_000


def check_toys():
    for width in (5, 6):
        spec = _spec(width)
        engine = special(spec)
        for start in range(len(spec[0])):
            assert engine.apply((start, ())) == (start, 0)
            for b in range(5):
                for n in range(3 * width + 1):
                    request = start, ((b, n), (FORM, 0), (LINE, 0))
                    assert engine.apply(request) == naive(spec, request)
    odd = special(_spec(5))
    assert odd.apply((0, ((WIDE, 2),))) == (4, 4)
    assert odd.apply((0, ((WIDE, 4),))) == (9, 12)
    assert odd.apply((1, ((WIDE, 2),))) == (5, 8)
    assert odd.apply((19, ((WIDE, 1),))) == (2, 18)
    assert odd.apply((5, ((FORM, 2),))) == (0, 52)


def check_samples():
    samples = []
    for seed in (1, 2):
        data = cases(seed)
        assert list(data) == ["label-printer"] and data == cases(seed)
        spec, requests = data["label-printer"]
        validate(spec, requests)
        samples.append((spec, requests, special(spec)))
    assert samples[0][2].apply((71, ((WIDE, 1), (PAD, 16)))) == (18, 22)
    saved = []
    assert len(samples[0][1]) == len(samples[1][1])
    for i in range(len(samples[0][1])):
        for spec, requests, engine in samples:
            request = requests[i]
            got = engine.apply(request)
            expected = naive(spec, request)
            assert type(got) is tuple and all(type(v) is int for v in got)
            assert got == expected and engine.apply(request) == expected
            saved.append((got, expected))
    limit = 2**63 - 1
    for seed, (spec, requests, engine) in enumerate(samples, 1):
        for start in (0, len(spec[0]) - 1):
            for b in (PAD, TEXT, WIDE, LINE, FORM):
                request = start, ((b, limit), (WIDE, 0), (TEXT, 1))
                assert engine.apply(request) == powered(spec, request)
            mixed = start, ((WIDE, limit), (PAD, limit - 1), (LINE, 0),
                            (FORM, limit), (TEXT, limit), (WIDE, limit - 2))
            assert engine.apply(mixed) == powered(spec, mixed)
        assert (spec, requests) == cases(seed)["label-printer"]
    return saved


if __name__ == "__main__":
    check_toys()
    answers = check_samples()
    assert all(got == expected for got, expected in answers)
    print("ok")
