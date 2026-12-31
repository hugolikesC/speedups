"""Check the slideshow input contract, small replays and album cycles."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from workload import direct, generate


def replay(nxt, cost, queries):
    result = []
    for start, count in queries:
        # Record every screen including the one still visible at the end.
        screens = [start]
        while len(screens) <= count:
            screens.append(nxt[screens[-1]])
        last = screens.pop()
        result.append((last, sum(cost[photo] for photo in screens)))
    return tuple(result)


def check_shape(data, n, m, horizon):
    assert type(data) is tuple and len(data) == 3
    nxt, cost, queries = data
    assert type(nxt) is tuple and len(nxt) == n
    assert type(cost) is tuple and len(cost) == n
    assert type(queries) is tuple and len(queries) == m
    assert all(type(i) is int and 0 <= i < n for i in nxt)
    assert all(type(t) is int and 3000 <= t <= 18750 and t % 250 == 0 for t in cost)
    # Once inside a saved selection, advances form disjoint permutations.
    visible = set(nxt)
    assert {nxt[i] for i in visible} == visible
    for request in queries:
        assert type(request) is tuple and len(request) == 2
        photo, moves = request
        assert type(photo) is int and 0 <= photo < n
        assert type(moves) is int and horizon // 2 <= moves <= horizon
    if m:
        assert queries[0][1] == horizon


def check_pair(seed, n, m, horizon):
    data = generate(seed, n, m, horizon)
    check_shape(data, n, m, horizon)
    assert data == generate(seed, n, m, horizon)
    zero = generate(seed, n, m, 0)
    check_shape(zero, n, m, 0)
    assert zero[:2] == data[:2]
    assert zero[2] == tuple((photo, 0) for photo, _ in data[2])
    return data


def small():
    for seed in range(-6, 10):
        for j, n in enumerate((1, 2, 3, 7, 8, 13, 21, 32, 47, 61, 83, 127, 211, 257)):
            m = (seed * 13 + j * 7) % 37
            horizon = (seed * 17 + j * 9) % 73
            data = check_pair(seed, n, m, horizon)
            result = direct(*data)
            assert type(result) is tuple and len(result) == m
            for pair in result:
                assert type(pair) is tuple and len(pair) == 2
                assert all(type(x) is int for x in pair)
            assert result == replay(*data), (seed, n, m, horizon)


def hand_worked():
    # Album order 2, 0, 3, 1 with only 2 and 3 selected. Photo 0 is still
    # on screen after an edit. Its first three advances charge 5250, 9250
    # and 5250 ms, leaving photo 3 visible with no further charge.
    nxt = (3, 2, 3, 2)
    cost = (5250, 7250, 5250, 9250)
    queries = ((0, 0), (0, 1), (0, 3), (2, 2), (3, 5), (1, 4), (0, 3))
    expected = ((0, 0), (3, 5250), (3, 19750), (2, 14500),
                (2, 38250), (3, 27000), (3, 19750))
    assert direct(nxt, cost, queries) == expected
    assert direct(nxt, cost, ()) == ()
    assert direct((0,), (3000,), ((0, 2),)) == ((0, 6000),)


def generation_only():
    previous = None
    for seed in (1, 37, 54321):
        data = check_pair(seed, 2048, 320, 10**15)
        nxt, cost, queries = data
        visible = set(nxt)
        assert 1 < len(visible) < len(nxt)
        assert len(set(cost)) > 1 and len({k for _, k in queries}) > 1
        starts = {i for i, _ in queries}
        assert starts & visible and starts - visible
        if previous is not None:
            assert all(x != y for x, y in zip(previous, data))
        previous = data


if __name__ == "__main__":
    hand_worked()
    small()
    generation_only()
