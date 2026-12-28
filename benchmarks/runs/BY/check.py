"""Standalone differential checks for the drum counter."""

from workload import cases, special


MAX_COUNT = (1 << 63) - 1


def walk(spec, state, symbol, count):
    nexts, costs = spec
    total = 0
    for _ in range(count):
        total += costs[state][symbol]
        state = nexts[state][symbol]
    return state, total


def reference(spec, request, *, large=False):
    state, runs = request
    total = 0
    for symbol, count in runs:
        if large:
            # Every fixed gear returns to its initial tooth in S pulses.
            size = len(spec[0])
            blocks, count = divmod(count, size)
            end, cost = walk(spec, state, symbol, size)
            assert end == state
            total += blocks * cost
        state, cost = walk(spec, state, symbol, count)
        total += cost
    return state, total


def check_reply(reply, expected):
    assert type(reply) is tuple and len(reply) == 2
    assert all(type(value) is int for value in reply)
    assert reply == expected, (reply, expected)


def sample(seed):
    data = cases(seed)
    assert data == cases(seed) and list(data) == ["drum-counter"]
    spec, requests = data["drum-counter"]
    nexts, costs = spec
    assert len(nexts) == len(costs) == 64
    assert all(len(row) == 12 for row in nexts + costs)
    assert 64 <= len(requests) <= 100
    assert len({start for start, _ in requests}) > 1
    steps = 0
    zero = False
    for start, runs in requests:
        assert 0 <= start < 64 and type(runs) is tuple and len(runs) <= 64
        for symbol, count in runs:
            assert 0 <= symbol < 12 and 0 <= count <= 368
            steps += count
            zero |= count == 0
    assert zero and 100_000 <= steps <= 1_000_000
    return spec, requests


def stress(spec, counter):
    boundaries = (0, 1, 7, 8, 9, 15, 16, 17, 31, 32, 33, 63, 64, 65, MAX_COUNT)
    for start, row in enumerate(spec[0]):
        for symbol in range(len(row)):
            for count in boundaries:
                request = start, ((symbol, count),)
                expected = reference(spec, request, large=True)
                check_reply(counter.apply(request), expected)
    mixed = tuple((i % 12, MAX_COUNT - i) for i in range(64))
    for runs in (mixed, ((5, MAX_COUNT),) * 64, ((11, MAX_COUNT),) * 64):
        request = 37, runs
        check_reply(counter.apply(request), reference(spec, request, large=True))


def main():
    # Three teeth, strides +1, -1 and 0. Reverse motion from zero borrows a turn.
    toy = (((1, 2, 0), (2, 0, 1), (0, 1, 2)),
           ((0, -1, 0), (0, 0, 0), (1, 0, 0)))
    counter = special(toy)
    check_reply(counter.apply((0, ((1, 1),))), (2, -1))
    check_reply(counter.apply((2, ((0, 1),))), (0, 1))
    check_reply(counter.apply((1, ((2, MAX_COUNT),))), (1, 0))
    check_reply(counter.apply((0, ((1, MAX_COUNT), (0, MAX_COUNT)))), (0, 0))

    a, left = sample(1)
    b, right = sample(2)
    assert a != b and len(left) == len(right)
    assert [len(r) for _, r in left] != [len(r) for _, r in right]
    first, second = special(a), special(b)
    saved = []
    for x, y in zip(left, right):
        for reply, expected in ((first.apply(x), reference(a, x)),
                                (second.apply(y), reference(b, y))):
            check_reply(reply, expected)
            saved.append((reply, expected))
    stress(a, first)
    stress(b, second)
    del first, second
    for reply, expected in saved:
        check_reply(reply, expected)
    print("Drum counter checks passed.")


if __name__ == "__main__":
    main()
