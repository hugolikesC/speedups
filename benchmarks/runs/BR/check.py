"""Replay the synthetic schedules and probe saturation boundaries."""

from workload import cases, special


MAX_COUNT = (1 << 63) - 1


def reference(spec, request):
    nexts, costs = spec
    state, runs = request
    total = 0
    for b, count in runs:
        while count:
            end = nexts[state][b]
            charge = costs[state][b]
            if end == state:
                total += count * charge
                break
            total += charge
            state = end
            count -= 1
    return state, total


def compare(engine, spec, request):
    expected = reference(spec, request)
    reply = engine.apply(request)
    assert type(reply) is tuple and all(type(x) is int for x in reply)
    assert reply == expected, (request, reply, expected)
    return reply, expected


def sample(seed):
    data = cases(seed)
    assert data == cases(seed)
    (name,) = data
    assert name == "thermostat-cycles"
    spec, requests = data[name]
    nexts, costs = spec
    size, width = len(nexts), len(nexts[0])
    assert 2 <= size <= 96 and 1 <= width <= 16
    for table, lo, hi in ((nexts, 0, size - 1), (costs, -10**9, 10**9)):
        assert type(table) is tuple and len(table) == size
        for row in table:
            assert type(row) is tuple and len(row) == width
            assert all(type(x) is int and lo <= x <= hi for x in row)
    assert type(requests) is list and 64 <= len(requests) <= 100
    assert len({s for s, _ in requests}) > 1
    steps, zero = 0, False
    for s, runs in requests:
        assert type(s) is int and 0 <= s < size
        assert type(runs) is tuple and len(runs) <= 64
        for b, n in runs:
            assert type(b) is int and 0 <= b < width
            assert type(n) is int and 0 <= n <= MAX_COUNT
            steps += n
            zero |= n == 0
    assert zero and 100_000 <= steps <= 1_000_000
    return spec, requests


def stress(spec):
    nexts, _ = spec
    engine = special(spec)
    width = len(nexts[0])
    for s in range(len(nexts)):
        compare(engine, spec, (s, ()))
        for b in range(width):
            t, h = s, 0
            while nexts[t][b] != t:
                t = nexts[t][b]
                h += 1
                assert h < len(nexts)
            for n in (0, 1, max(0, h - 1), h, h + 1, MAX_COUNT):
                compare(engine, spec, (s, ((b, n),)))
        both = tuple(range(width)) + tuple(reversed(range(width)))
        runs = tuple((b, MAX_COUNT - i) for i, b in enumerate(both))
        compare(engine, spec, (s, runs))


def main():
    # A non-unit stride in each direction, with state-dependent hold charges.
    toy = (tuple((min(7, s + 3), s, max(0, s - 2)) for s in range(8)),
           tuple((s - 3, -10**9 + s, 10**9 - s) for s in range(8)))
    assert special(toy).apply((1, ((0, 3), (1, 0)))) == (7, 3)
    stress(toy)
    a, first = sample(1)
    b, second = sample(2)
    assert a != b and first != second
    assert [len(r) for _, r in first] != [len(r) for _, r in second]
    left, right = special(a), special(b)
    saved = []
    for x, y in zip(first, second, strict=True):
        saved.append(compare(left, a, x))
        saved.append(compare(right, b, y))
    compare(left, a, first[0])
    compare(right, b, second[0])
    del left, right
    stress(a)
    stress(b)
    assert all(reply == expected for reply, expected in saved)
    print("Thermostat checks passed")


if __name__ == "__main__":
    main()
