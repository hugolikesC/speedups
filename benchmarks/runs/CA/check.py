"""Standalone contract and differential checks for billing credits."""

from workload import _spec, cases, special


MAX = 2**63 - 1


def reference(spec, request):
    nexts, costs = spec
    state, runs = request
    total = 0
    for event, count in runs:
        # Every generated run is replayed literally. Only huge stress
        # counts use a generic repeated-state shortcut.
        if count > 1000:
            seen = {}
            while count and state not in seen:
                seen[state] = count, total
                total += costs[state][event]
                state = nexts[state][event]
                count -= 1
            if count:
                old_count, old_total = seen[state]
                loops, count = divmod(count, old_count - count)
                total += loops * (total - old_total)
        for _ in range(count):
            total += costs[state][event]
            state = nexts[state][event]
    return state, total


def check_reply(engine, spec, request):
    expected = reference(spec, request)
    got = engine.apply(request)
    assert type(got) is tuple and all(type(x) is int for x in got)
    assert got == expected, (request, got, expected)
    return got, expected


def sample(seed):
    data = cases(seed)
    assert list(data) == ["billing-credits"]
    spec, requests = data["billing-credits"]
    assert type(spec) is tuple and len(spec) == 2
    size = len(spec[0])
    assert 2 <= size <= 96
    for table, low, high in ((spec[0], 0, size - 1), (spec[1], -10**9, 10**9)):
        assert type(table) is tuple and len(table) == size
        for row in table:
            assert type(row) is tuple and len(row) == 6
            assert all(type(x) is int and low <= x <= high for x in row)
    assert type(requests) is list and 64 <= len(requests) <= 100
    assert len({start for start, _ in requests}) > 1
    steps, zero = 0, False
    for request in requests:
        start, runs = request
        assert type(request) is tuple and type(start) is int and 0 <= start < size
        assert type(runs) is tuple and len(runs) <= 64
        for run in runs:
            event, count = run
            assert type(run) is tuple and type(event) is int and 0 <= event < 6
            assert type(count) is int and 0 <= count <= MAX
            steps += count
            zero |= count == 0
    assert zero and 100_000 <= steps <= 1_000_000
    return spec, requests


def stress(spec):
    engine = special(spec)
    for state in range(len(spec[0])):
        check_reply(engine, spec, (state, ()))
        for event in range(6):
            for count in (*range(18), 63, MAX - 1, MAX):
                check_reply(engine, spec, (state, ((event, count),)))
        runs = ((3, MAX), (5, 1), (2, MAX), (1, 0), (4, 2),
                (0, MAX - 7), (1, MAX), (1, 1), (3, 0))
        check_reply(engine, spec, (state, runs * 9))


def interleave(samples):
    engines = [special(spec) for spec, _ in samples]
    saved = []
    for i in range(max(len(requests) for _, requests in samples)):
        for engine, (spec, requests) in zip(engines, samples):
            if i < len(requests):
                saved.append(check_reply(engine, spec, requests[i]))
    for engine, (spec, requests) in zip(engines, samples):
        check_reply(engine, spec, requests[0])
    return saved


def main():
    toy = _spec(((1, 10, 5), (3, 16, 4), (5, 20, 3)))
    engine = special(toy)
    assert engine.apply((95, ((3, 2),))) == (15, -10)
    assert engine.apply((95, ((3, 2), (5, 1), (2, 9)))) == (88, 76)
    assert engine.apply((7, ((2, 1),))) == (8, 20)
    stress(toy)
    samples = [sample(seed) for seed in (1, 2)]
    assert samples[0][0] != samples[1][0]
    assert [len(r) for _, r in samples[0][1]] != [len(r) for _, r in samples[1][1]]
    saved = interleave(samples)
    for seed, (spec, requests) in enumerate(samples, 1):
        stress(spec)
        assert cases(seed)["billing-credits"] == (spec, requests)
    assert all(got == expected for got, expected in saved)
    print("Billing credit checks passed.")


if __name__ == "__main__":
    main()
