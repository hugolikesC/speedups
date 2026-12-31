"""Validate board shapes, reproducibility and exact replay at small horizons."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def schema(data, n, m, horizon):
    assert type(data) is tuple and len(data) == 3
    nxt, cost, queries = data
    assert all(type(table) is tuple for table in data)
    assert len(nxt) == len(cost) == n and len(queries) == m
    # A channel is a run of consecutive arrows ending in a backward arrow.
    # A main loop closes on itself. A feeder must enter an older channel
    # without crossing the boundary of the most recent board.
    board = -1
    channel = 0
    for i, target in enumerate(nxt):
        assert type(target) is int and 0 <= target < n and target <= i + 1
        if target == i + 1:
            continue
        if target == channel:
            board = channel
            assert cost[board] > 0
            assert n == 1 or (i > board and cost[i] < 0)
        else:
            assert 0 <= board <= target < channel
        channel = i + 1
    assert channel == n
    assert all(type(x) is int and -1000000 <= x <= 1000000 for x in cost)
    for request in queries:
        assert type(request) is tuple and len(request) == 2
        start, steps = request
        assert type(start) is type(steps) is int
        assert 0 <= start < n and horizon // 2 <= steps <= horizon
    assert not m or queries[0][1] == horizon


def replay(nxt, cost, start, bells):
    # Trace the route first, then value all tiles except the destination.
    history = [start]
    while len(history) <= bells:
        history.append(nxt[history[-1]])
    return history[-1], sum(cost[tile] for tile in history[:-1])


def check():
    # From tile 3 five bells follow 3, 4, 1, 2, 0, 1 and pay
    # -1 + 3 + 0 - 2 + 4 = 4. The last tile has not paid again.
    sample = ((1, 2, 0, 4, 1), (4, 0, -2, -1, 3),
              ((3, 0), (3, 1), (3, 2), (3, 5), (2, 4), (3, 5), (0, 3)))
    assert direct(*sample) == ((3, 0), (4, -1), (1, 2), (1, 4), (0, 0), (1, 4), (0, 2))

    sizes = (1, 2, 3, 4, 5, 11, 12, 17, 31, 32, 48, 79, 80, 81, 96, 173)
    for i in range(240):
        seed = 223 * i - 431
        n = sizes[i % len(sizes)]
        m = (11 * i + 4) % 27
        horizon = (19 * i) % 73
        data = generate(seed, n, m, horizon)
        schema(data, n, m, horizon)
        assert data == generate(seed, n, m, horizon)
        nxt, cost, queries = data
        longer = generate(seed, n, m, 10**15)
        schema(longer, n, m, 10**15)
        assert longer[:2] == data[:2]
        assert [x for x, _ in longer[2]] == [x for x, _ in queries]
        answers = direct(*data)
        assert type(answers) is tuple and len(answers) == m
        for pair, request in zip(answers, queries):
            assert type(pair) is tuple and len(pair) == 2
            assert type(pair[0]) is type(pair[1]) is int
            assert pair == replay(nxt, cost, *request)

    first = generate(1, 1024, 512, 10**15)
    second = generate(2, 1024, 512, 10**15)
    for data in (first, second):
        schema(data, 1024, 512, 10**15)
        assert min(data[1]) < 0 < max(data[1])
        assert len({x for x, _ in data[2]}) > 1
        assert len({k for _, k in data[2]}) > 1
    assert all(a != b for a, b in zip(first, second))
    print("Passed the hand replay, 240 small batches and large-horizon generation.")


if __name__ == "__main__":
    check()
