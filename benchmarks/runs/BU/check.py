"""Standalone correctness checks for the abstract elevator."""

from workload import DOWN, STOP, UP, _table, cases, special


MAX = (1 << 63) - 1


def _reference(spec, request):
    nexts, costs = spec
    state, runs = request
    total = 0
    for symbol, count in runs:
        # Step literally. For long runs, verify the self-loop before
        # charging the unvisited tail at its constant rate.
        steps = min(count, len(nexts))
        for _ in range(steps):
            total += costs[state][symbol]
            state = nexts[state][symbol]
        if steps < count:
            assert nexts[state][symbol] == state
            total += (count - steps) * costs[state][symbol]
    return state, total


def _compare(engine, spec, request):
    answer = engine.apply(request)
    expected = _reference(spec, request)
    assert type(answer) is tuple and all(type(x) is int for x in answer)
    assert answer == expected, (request, answer, expected)
    return answer, expected


def _toy():
    spec = _table([1, 2, 3], [5, 6, 7], [7, 10], [-6, -8], 4, 9)
    assert spec == (
        ((0, 4, 0),) * 3 + ((3, 7, 2),) * 3 + ((6, 6, 5),) * 3,
        ((1, 11, 1), (6, 7, 6), (6, 16, 6),
         (2, 14, -2), (8, 10, 3), (8, 19, -6),
         (3, 3, -4), (10, 10, 1), (10, 10, -8)),
    )
    engine = special(spec)
    assert engine.apply((0, ((UP, 2), (DOWN, 1)))) == (5, 22)
    assert engine.apply((0, ((UP, 3), (DOWN, 1)))) == (5, 27)
    assert engine.apply((8, ((UP, 0), (DOWN, 2)))) == (2, -14)
    assert engine.apply((7, ((UP, MAX), (STOP, MAX)))) == (6, 6 * MAX + 7)
    runs = [(b, n) for b in (STOP, UP, DOWN) for n in (0, 1, 2, 3, 4, MAX)]
    for state in range(9):
        _compare(engine, spec, (state, ()))
        for first in runs:
            for second in runs:
                _compare(engine, spec, (state, (first, second)))


def _sample(seed):
    data = cases(seed)
    assert list(data) == ["elevator-stops"]
    spec, requests = data["elevator-stops"]
    nexts, costs = spec
    size = len(nexts)
    assert type(spec) is tuple and 2 <= size == len(costs) <= 96
    for table, low, high in ((nexts, 0, size - 1), (costs, -10**9, 10**9)):
        assert type(table) is tuple
        for row in table:
            assert type(row) is tuple and len(row) == 3
            assert all(type(x) is int and low <= x <= high for x in row)
    assert type(requests) is list and len(requests) == 80
    assert len({start for start, runs in requests}) > 1
    counts = []
    for request in requests:
        start, runs = request
        assert type(request) is tuple and type(start) is int and 0 <= start < size
        assert type(runs) is tuple and len(runs) <= 64
        for run in runs:
            symbol, n = run
            assert type(run) is tuple and type(symbol) is int and 0 <= symbol < 3
            assert type(n) is int and 0 <= n <= MAX
            counts.append(n)
    assert 0 in counts and 100_000 <= sum(counts) <= 1_000_000
    return spec, requests


def _stress(engine, spec):
    top = len(spec[0]) // 3 - 1
    for state in range(len(spec[0])):
        floor = state // 3
        for symbol, distance in enumerate((0, top - floor, floor)):
            counts = (0, 1, max(0, distance - 1), distance, distance + 1, distance + 2, MAX)
            for n in counts:
                _compare(engine, spec, (state, ((symbol, n),)))
        runs = ((UP, top - floor), (STOP, 0), (DOWN, MAX), (STOP, MAX)) * 16
        _compare(engine, spec, (state, runs))


def _interleave():
    a, b = _sample(1), _sample(2)
    assert a[0] != b[0]
    assert [len(r) for _, r in a[1]] != [len(r) for _, r in b[1]]
    engines = [(special(spec), spec, requests) for spec, requests in (a, b)]
    saved = []
    for i in range(len(a[1])):
        for engine, spec, requests in engines:
            saved.append(_compare(engine, spec, requests[i]))
    for engine, spec, requests in engines:
        _stress(engine, spec)
        for request in reversed(requests):
            _compare(engine, spec, request)
    assert (a, b) == (_sample(1), _sample(2))
    return saved


def main():
    _toy()
    saved = _interleave()
    assert all(answer == expected for answer, expected in saved)
    print("Elevator checks passed.")


if __name__ == "__main__":
    main()
