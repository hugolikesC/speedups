"""Standalone checks for tabbed-lines."""

from workload import _layout, cases, special


def _naive(spec, request):
    nexts, costs = spec
    state, runs = request
    total = 0
    for symbol, count in runs:
        for _ in range(count):
            total += costs[state][symbol]
            state = nexts[state][symbol]
    return state, total


def _powers(spec, request):
    # Independent oracle for counts too large to step through.
    nexts, costs = spec
    state, runs = request
    total = 0
    for symbol, count in runs:
        jump = [(row[symbol], fee[symbol]) for row, fee in zip(nexts, costs)]
        while count:
            if count & 1:
                state, gain = jump[state]
                total += gain
            count >>= 1
            jump = [(jump[t][0], c + jump[t][1]) for t, c in jump]
    return state, total


def _check(engine, request, expected):
    answer = engine.apply(request)
    assert type(answer) is tuple and all(type(x) is int for x in answer)
    assert answer == expected, (request, expected, answer)
    return answer


def _sample(seed):
    sample = cases(seed)
    assert list(sample) == ["tabbed-lines"] and sample == cases(seed)
    spec, requests = sample["tabbed-lines"]
    nexts, costs = spec
    states, symbols = len(nexts), len(nexts[0])
    assert 2 <= states <= 96 and 1 <= symbols <= 16
    for table, low, high in ((nexts, 0, states - 1), (costs, -10**9, 10**9)):
        assert type(table) is tuple and len(table) == states
        for row in table:
            assert type(row) is tuple and len(row) == symbols
            assert all(type(x) is int and low <= x <= high for x in row)
    assert type(requests) is list and 64 <= len(requests) <= 100
    assert len({s for s, _ in requests}) > 1
    steps = 0
    has_zero = False
    for s, runs in requests:
        assert type(s) is int and 0 <= s < states
        assert type(runs) is tuple and len(runs) <= 64
        for b, n in runs:
            assert type(b) is int and 0 <= b < symbols
            assert type(n) is int and 0 <= n <= 2**63 - 1
            steps += n
            has_zero |= n == 0
    assert has_zero and 100_000 <= steps <= 1_000_000
    return spec, requests


def _interleaved():
    a, b = _sample(1), _sample(2)
    assert a[0] != b[0]
    assert [len(r) for _, r in a[1]] != [len(r) for _, r in b[1]]
    engines = (special(a[0]), special(b[0]))
    saved = []
    for i in range(max(len(a[1]), len(b[1]))):
        for engine, (spec, requests) in zip(engines, (a, b)):
            if i < len(requests):
                request = requests[i]
                expected = _naive(spec, request)
                saved.append((_check(engine, request, expected), expected))
    for engine, (spec, requests) in zip(engines, (a, b)):
        for request in reversed(requests[:5]):
            _check(engine, request, _naive(spec, request))
    return saved


def main():
    saved = _interleaved()
    assert all(answer == expected for answer, expected in saved)

    spec = _layout(4, ("  \txxxxx", "a\t\tb", ""))
    engine = special(spec)
    _check(engine, (3, ()), (3, 0))
    _check(engine, (0, ((1, 2),)), (0, 8))
    _check(engine, (3, ((1, 0), (3, 2))), (0, 19))
    _check(engine, (1, ((0, 6), (2, 0), (0, 2))), (1, 8))
    _check(engine, (3, ((2, 4), (4, 1), (5, 1))), (0, 9))

    largest = 2**63 - 1
    for phase in range(4):
        for symbol in range(6):
            for n in (0, 1, 2, 3, 4, 5, 17):
                request = (phase, ((symbol, n), (1, 1), (0, 3)))
                _check(engine, request, _naive(spec, request))
            for n in (2**62, largest - 1, largest):
                request = (phase, ((symbol, n), (2, 0), (0, largest)))
                _check(engine, request, _powers(spec, request))
    request = (3, ((0, largest), (1, largest), (3, largest), (4, 0)) * 20)
    _check(engine, request, _powers(spec, request))
    print("tabbed-lines checks passed")


if __name__ == "__main__":
    main()
