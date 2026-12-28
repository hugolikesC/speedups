"""Replay the generated games and check boundary cases without timing."""

from workload import cases, special


def _naive(spec, request):
    nexts, costs = spec
    state, runs = request
    total = 0
    for b, count in runs:
        for _ in range(count):
            total += costs[state][b]
            state = nexts[state][b]
    return state, total


def _sample(seed):
    samples = cases(seed)
    assert list(samples) == ["arcade-streaks"] and samples == cases(seed)
    spec, requests = samples["arcade-streaks"]
    assert type(spec) is tuple and len(spec) == 2
    for matrix, low, high in ((spec[0], 0, 7), (spec[1], -10**9, 10**9)):
        assert type(matrix) is tuple and len(matrix) == 8
        for row in matrix:
            assert type(row) is tuple and len(row) == 5
            assert all(type(v) is int and low <= v <= high for v in row)
    assert type(requests) is list and len(requests) == 90
    counts = []
    for start, runs in requests:
        assert type(start) is int and 0 <= start < 8
        assert type(runs) is tuple and 57 <= len(runs) <= 64
        for b, n in runs:
            assert type(b) is int and 0 <= b < 5
            assert type(n) is int and (0 <= n <= 4 or 400 <= n <= 640)
            counts.append(n)
        assert sum(n >= 400 for _, n in runs) == 3
    assert len({start for start, _ in requests}) > 1 and 0 in counts
    assert 100_000 <= sum(counts) <= 1_000_000
    return spec, requests


def _boundaries(spec, engine):
    for s in range(8):
        assert engine.apply((s, ())) == (s, 0)
        for b in range(5):
            for n in range(18):
                req = (s, ((b, n),))
                assert engine.apply(req) == _naive(spec, req)
    assert engine.apply((6, ((2, 3), (0, 0), (1, 1)))) == (6, 246)
    n = 2**63 - 1
    assert engine.apply((7, ((0, n),))) == (0, -10 * n - 35)
    assert engine.apply((7, ((1, n),))) == (0, 2 * (n + 28))
    assert engine.apply((0, ((2, n),))) == (7, 10 * (8 * n - 28))
    assert engine.apply((0, ((3, n),))) == (7, 20 * (8 * n - 28))
    # A double advance visits multipliers 1, 3, 5, 7 before staying at 8.
    bonus = spec[1][0][4]
    assert engine.apply((0, ((4, n),))) == (7, bonus * (8 * n - 16))
    runs = ((3, n), (0, 0), (0, n), (2, n)) * 16
    # Each block starts and ends at the cap. Only the last run ramps up.
    points = 16 * (160 * n - 10 * n - 35 + 10 * (8 * n - 28))
    assert engine.apply((7, runs)) == (7, points)


def _interleave():
    a, games_a = _sample(1)
    b, games_b = _sample(2)
    assert a != b
    assert [len(r) for _, r in games_a] != [len(r) for _, r in games_b]
    engines = (special(a), special(b))
    saved = []
    for pair in zip(games_a, games_b):
        for spec, engine, game in zip((a, b), engines, pair):
            expected = _naive(spec, game)
            reply = engine.apply(game)
            assert type(reply) is tuple and all(type(v) is int for v in reply)
            assert reply == expected == engine.apply(game)
            saved.append((reply, expected))
    for spec, engine in zip((a, b), engines):
        _boundaries(spec, engine)
    return saved


if __name__ == "__main__":
    answers = _interleave()
    assert all(reply == expected for reply, expected in answers)
    print("OK: both seeds, all games, boundaries, interleaving and saved replies")
