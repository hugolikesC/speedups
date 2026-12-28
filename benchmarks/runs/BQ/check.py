"""Replay both workloads and check the governor against the transition tables."""

from workload import _device, cases, special


MAX_COUNT = 2**63 - 1


def reference(spec, request):
    nexts, costs = spec
    state, runs = request
    total = 0
    for symbol, count in runs:
        # Replay every generated tick. For huge stress runs the table must
        # have settled at a self-loop after at most one visit per state.
        steps = count if count <= 1024 else len(nexts)
        for _ in range(steps):
            total += costs[state][symbol]
            state = nexts[state][symbol]
        if steps < count:
            assert nexts[state][symbol] == state
            total += (count - steps) * costs[state][symbol]
    return state, total


def sample(seed):
    data = cases(seed)
    assert list(data) == ["device-power-budget"] and data == cases(seed)
    spec, requests = data["device-power-budget"]
    nexts, costs = spec
    size, width = len(nexts), len(nexts[0])
    assert 2 <= size <= 96 and 1 <= width <= 16
    for table, low, high in ((nexts, 0, size - 1), (costs, -10**9, 10**9)):
        assert type(table) is tuple and len(table) == size
        for row in table:
            assert type(row) is tuple and len(row) == width
            assert all(type(x) is int and low <= x <= high for x in row)
    assert type(requests) is list and 64 <= len(requests) <= 100
    assert len({s for s, _ in requests}) > 1
    steps = 0
    zero = reset = False
    for start, runs in requests:
        assert type(start) is int and 0 <= start < size
        assert type(runs) is tuple and len(runs) <= 64
        for symbol, count in runs:
            assert type(symbol) is int and 0 <= symbol < width
            assert type(count) is int and 0 <= count <= MAX_COUNT
            steps += count
            zero |= count == 0
            reset |= symbol == width - 1 and count > 0
    assert zero and reset and 100_000 <= steps <= 1_000_000
    return spec, requests


def verify(engine, request, expected):
    reply = engine.apply(request)
    assert type(reply) is tuple and all(type(x) is int for x in reply)
    assert reply == expected, (request, reply, expected)
    return reply


def stress(spec, engine):
    nexts, costs = spec
    size, width = len(nexts), len(nexts[0])
    for start in range(size):
        verify(engine, (start, ()), (start, 0))
        for symbol in range(width):
            state, total = start, 0
            for count in range(size + 1):
                verify(engine, (start, ((symbol, count),)), (state, total))
                total += costs[state][symbol]
                state = nexts[state][symbol]
            runs = ((symbol, MAX_COUNT), (7, 0), (5, 1), (7, 2), (symbol, 3))
            request = start, runs
            verify(engine, request, reference(spec, request))
    request = size - 1, ((6, MAX_COUNT), (7, MAX_COUNT)) * 32
    verify(engine, request, reference(spec, request))


def replay():
    first, second = sample(1), sample(2)
    assert first[0] != second[0]
    assert [len(r) for _, r in first[1]] != [len(r) for _, r in second[1]]
    toy = _device(7, 5)
    example = (2, ((1, 2), (5, 3), (7, 1), (4, 2)))
    assert reference(toy, example) == (5, 43)
    streams = [(spec, requests, special(spec))
               for spec, requests in (first, second, (toy, [example]))]
    saved = []
    for i in range(max(len(requests) for _, requests, _ in streams)):
        for spec, requests, engine in streams:
            if i < len(requests):
                expected = reference(spec, requests[i])
                saved.append((verify(engine, requests[i], expected), expected))
    for spec, _, engine in streams:
        stress(spec, engine)
    return saved


if __name__ == "__main__":
    results = replay()
    assert all(reply == expected for reply, expected in results)
    print("Both samples, boundary cases and saved replies passed.")
