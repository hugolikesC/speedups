"""Run bounded differential checks with python3 -B check.py."""

from itertools import zip_longest

from workload import cases, special


MAX_COUNT = (1 << 63) - 1


def literal(spec, request):
    nexts, costs = spec
    state, runs = request
    total = 0
    for symbol, count in runs:
        for _ in range(count):
            total += costs[state][symbol]
            state = nexts[state][symbol]
    return state, total


def check_reply(actual, expected):
    assert type(actual) is tuple and all(type(x) is int for x in actual)
    assert actual == expected, (actual, expected)


def stress(spec):
    engine = special(spec)
    nexts, costs = spec
    states = range(len(nexts))
    for b in range(4):
        period = len(nexts) // (2 * b) if b else 1
        for s in states:
            for count in (0, 1, 2, period - 1, period, period + 1, 2 * period):
                request = (s, ((b, count),))
                check_reply(engine.apply(request), literal(spec, request))

        # Independently compose powers of two for the maximum legal count.
        power = [(nexts[s][b], costs[s][b]) for s in states]
        result = [(s, 0) for s in states]
        for _ in range(MAX_COUNT.bit_length()):
            result = [(power[t][0], w + power[t][1]) for t, w in result]
            power = [(power[t][0], w + power[t][1]) for t, w in power]
        for s in states:
            request = (s, ((b, MAX_COUNT), (0, 0), (3, 1), (0, 2)))
            end, weight = result[s]
            target, extra = literal(spec, (end, request[1][1:]))
            check_reply(engine.apply(request), (target, weight + extra))


def toy():
    # Six positions, including two disjoint three-step orbits at speed two.
    nexts = tuple((s & ~1,) + tuple((s + 2 * v) % 12 if s % 2 else s + 1
                                   for v in (1, 2, 3)) for s in range(12))
    unit = 10**9
    costs = tuple((s - unit, 7 * s - 11, 1 - 2 * s, unit - s)
                  for s in range(12))
    spec = nexts, costs
    stress(spec)
    engine = special(spec)
    check_reply(engine.apply((1, ((0, MAX_COUNT),))), (0, 1 - unit * MAX_COUNT))
    laps = MAX_COUNT // 2
    check_reply(engine.apply((2, ((3, MAX_COUNT),))),
                (3, unit - 2 + laps * (2 * unit - 12)))
    for s in range(12):
        runs = tuple((i % 4, (i * 7 + s) % 11) for i in range(64))
        check_reply(engine.apply((s, runs)), literal(spec, (s, runs)))


def sample(seed):
    generated = cases(seed)
    assert generated == cases(seed) and list(generated) == ["conveyor-shifts"]
    spec, requests = generated["conveyor-shifts"]
    nexts, costs = spec
    assert 2 <= len(nexts) == len(costs) <= 96 and len(nexts) % 12 == 0
    for rows, lo, hi in ((nexts, 0, len(nexts) - 1), (costs, -10**9, 10**9)):
        assert type(rows) is tuple
        for row in rows:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and lo <= x <= hi for x in row)
    assert type(requests) is list and 64 <= len(requests) <= 100
    assert len({s for s, _ in requests}) > 1
    steps = 0
    zero = False
    for s, runs in requests:
        assert type(s) is int and 0 <= s < len(nexts)
        assert type(runs) is tuple and len(runs) <= 64
        for b, n in runs:
            assert type(b) is int and 0 <= b < 4
            assert type(n) is int and 0 <= n <= MAX_COUNT
            steps += n
            zero |= n == 0
    assert zero and 100_000 <= steps <= 1_000_000
    stress(spec)
    return spec, requests


def interleave(samples):
    engines = [special(spec) for spec, _ in samples]
    saved = []
    for pair in zip_longest(*(requests for _, requests in samples)):
        for i, request in enumerate(pair):
            if request is not None:
                expected = literal(samples[i][0], request)
                answer = engines[i].apply(request)
                check_reply(answer, expected)
                saved.append((answer, expected))
    return saved


def main():
    toy()
    samples = [sample(seed) for seed in (1, 2)]
    assert samples[0][0] != samples[1][0] and samples[0][1] != samples[1][1]
    for answer, expected in interleave(samples):
        check_reply(answer, expected)
    spec, _ = samples[0]
    check_reply(special(spec).apply((0, ((1, 3), (0, 2)))), (4, 41))
    print("conveyor-shifts checks passed")


if __name__ == "__main__":
    main()
