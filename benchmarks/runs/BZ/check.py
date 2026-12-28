"""Deterministic checks for workload.py."""

from workload import _meter, cases, special


def reference(spec, request, *, skip_minutes=False):
    nexts, costs = spec
    state, runs = request
    total = 0
    for mask, seconds in runs:
        if skip_minutes:
            # Verify the return to this state by walking the table for a minute.
            minutes, seconds = divmod(seconds, 60)
            back, pulses = reference(spec, (state, ((mask, 60),)))
            assert back == state
            total += minutes * pulses
        for _ in range(seconds):
            total += costs[state][mask]
            state = nexts[state][mask]
    return state, total


def sample(seed):
    data = cases(seed)
    assert data == cases(seed) and list(data) == ["irrigation-meter"]
    spec, requests = data["irrigation-meter"]
    for table, upper in zip(spec, (59, 2)):
        assert type(table) is tuple and len(table) == 60
        for row in table:
            assert type(row) is tuple and len(row) == 8
            assert all(type(x) is int and 0 <= x <= upper for x in row)
    assert type(requests) is list and 64 <= len(requests) <= 100
    assert len({start for start, _ in requests}) > 1
    steps = 0
    zero = False
    for start, runs in requests:
        assert type(start) is int and 0 <= start < 60
        assert type(runs) is tuple and len(runs) <= 64
        window = 0
        for mask, count in runs:
            assert type(mask) is int and 0 <= mask < 8
            assert type(count) is int and 0 <= count <= 9000
            zero |= count == 0
            window += count
        assert 1800 <= window <= 9000 and window % 60 == 0
        steps += window
    assert zero and 100_000 <= steps <= 1_000_000
    return spec, requests


def exercise():
    toy = _meter((12, 24, 48))
    meter = special(toy)
    assert meter.apply((59, ((1, 2), (0, 300), (7, 3)))) == (35, 5)
    assert meter.apply((59, ((7, 1),))) == (23, 2)
    assert meter.apply((59, ((5, 1),))) == (59, 1)
    for state in range(60):
        for mask in range(8):
            for count in (0, 1, 59, 60, 61):
                request = state, ((mask, count),)
                assert meter.apply(request) == reference(toy, request)

    one, two = sample(1), sample(2)
    assert one[0] != two[0] and one[1] != two[1]
    engines = [(spec, requests, special(spec)) for spec, requests in (one, two)]
    saved = []
    for i in range(max(len(one[1]), len(two[1]))):
        for spec, requests, engine in engines:
            if i < len(requests):
                request = requests[i]
                expected = reference(spec, request)
                reply = engine.apply(request)
                assert type(reply) is tuple and all(type(x) is int for x in reply)
                assert reply == expected
                saved.append((reply, expected))

    limit = 2**63 - 1
    for request in (
        (59, ()),
        (42, ((7, 0), (1, 0))),
        (59, ((0, limit),)),
        (0, ((7, limit), (7, limit), (0, 0), (3, 1))),
        (58, tuple((i % 8, limit - i) for i in range(80))),
    ):
        for spec, _, engine in engines:
            expected = reference(spec, request, skip_minutes=True)
            assert engine.apply(request) == expected
            assert engine.apply(request) == expected
    return saved


if __name__ == "__main__":
    answers = exercise()
    assert all(reply == expected for reply, expected in answers)
    print("Irrigation meter checks passed.")
