"""Verify line layout, generated inputs and the direct walk evaluator."""

import sys
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import _wrap, direct, generate


def validate(data, n, m, horizon):
    assert type(data) is tuple and len(data) == 3
    nxt, cost, queries = data
    assert type(nxt) is tuple and len(nxt) == n
    assert type(cost) is tuple and len(cost) == n
    assert type(queries) is tuple and len(queries) == m
    assert all(type(dest) is int and 0 <= dest < n for dest in nxt)
    assert all(type(charge) is int and 0 <= charge <= 10**6 for charge in cost)
    for query in queries:
        assert type(query) is tuple and len(query) == 2
        start, length = query
        assert type(start) is int and 0 <= start < n
        assert type(length) is int and horizon // 2 <= length <= horizon
    assert not m or queries[0][1] == horizon
    return nxt, cost, tuple(q[0] for q in queries)


def check_answers(data):
    nxt, cost, queries = data
    answers = direct(*data)
    assert type(answers) is tuple and len(answers) == len(queries)
    for (start, steps), pair in zip(queries, answers):
        assert type(pair) is tuple and len(pair) == 2
        assert type(pair[0]) is int and type(pair[1]) is int
        path = [start]
        while len(path) <= steps:
            path.append(nxt[path[-1]])
        assert pair == (path[-1], sum(cost[i] for i in path[:-1]))


def check_layout():
    # Exactly ten columns hold words of lengths four and five with their space.
    # From word 2 the five empty columns and lone following word cost 25 + 64.
    # From word 4 the terminal gap costs 16 // 4. A full lap thus costs 93.
    nxt, cost = [], []
    _wrap(nxt, cost, (4, 5, 1, 3, 6), 10, 0)
    assert nxt == [2, 3, 4, 0, 0]
    assert cost == [0, 9, 89, 0, 4]
    queries = ((0, 3), (1, 2), (4, 5), (2, 1), (3, 0), (0, 3))
    assert direct(tuple(nxt), tuple(cost), queries) == (
        (0, 93), (0, 9), (2, 97), (4, 89), (3, 0), (0, 93)
    )

    # Build a fresh string for every possible suffix instead of sliding a window.
    for size in range(1, 6):
        for words in product((1, 3, 5), repeat=size):
            text = ["x" * word for word in words]
            for width in (5, 10):
                nxt, cost = [1, 2], [0, 0]
                _wrap(nxt, cost, words, width, 1)
                for start in range(size):
                    end = size
                    while len(" ".join(text[start:end])) > width:
                        end -= 1
                    gap = width - len(" ".join(text[start:end]))
                    penalty = gap ** 2
                    if end == size:
                        penalty //= 4
                    elif end == size - 1:
                        penalty += 64
                    assert nxt[start + 2] == (1 if end == size else end + 2)
                    assert cost[start + 2] == penalty


def check():
    check_layout()
    signed = (
        (1, 2, 1, 3),
        (-5, 7, -13, -10**6),
        ((0, 5), (2, 0), (1, 8), (3, 6), (0, 5)),
    )
    check_answers(signed)
    cases = 0
    for seed in (-9, 0, 1, 57, 119, 2**65 + 3):
        for n in (1, 2, 6, 13, 29, 52, 87, 331):
            for m, horizon in ((0, 4), (1, 0), (7, 1), (12, 10), (19, 27)):
                data = generate(seed, n, m, horizon)
                fields = validate(data, n, m, horizon)
                assert data == generate(seed, n, m, horizon)
                changed = generate(seed, n, m, horizon + 13)
                assert fields == validate(changed, n, m, horizon + 13)
                check_answers(data)
                cases += 1
    assert cases == 240

    # Inspect long forecasts without following any of their transitions.
    base = validate(generate(73, 1800, 401, 0), 1800, 401, 0)
    nxt, cost, starts = base
    clips = sorted({dest for i, dest in enumerate(nxt) if dest <= i})
    assert len(clips) > 1 and clips[0] == 0
    for first, stop in zip(clips, clips[1:] + [len(nxt)]):
        assert all(dest == first or i < dest < stop
                   for i, dest in enumerate(nxt[first:stop], first))
    assert len(set(nxt)) < len(nxt)
    assert len(set(cost)) > 1 and len(set(starts)) > 1
    for limit in (10**15 - 1, 10**15):
        data = generate(73, 1800, 401, limit)
        assert validate(data, 1800, 401, limit) == base
        assert generate(73, 1800, 401, limit) == data
        assert len({steps for _, steps in data[2]}) > 1
    other = validate(generate(74, 1800, 401, 0), 1800, 401, 0)
    assert all(a != b for a, b in zip(base, other))


if __name__ == "__main__":
    check()
