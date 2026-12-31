"""Check guide previews by accumulating actual playback seconds."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def schema(case, n, m, horizon):
    assert type(case) is tuple and len(case) == 3
    nxt, cost, queries = case
    assert all(type(part) is tuple for part in case)
    assert len(nxt) == len(cost) == n and len(queries) == m
    assert all(type(x) is int and 0 <= x < n for x in nxt)
    assert all(type(x) is int and -42 <= x <= 28 for x in cost)
    for pair in queries:
        assert type(pair) is tuple and len(pair) == 2
        start, steps = pair
        assert type(start) is int and 0 <= start < n
        assert type(steps) is int and horizon // 2 <= steps <= horizon
    if m:
        assert queries[0][1] == horizon
    return nxt, cost, tuple(start for start, _ in queries)


def verify(case, expected=None):
    nxt, cost, queries = case
    result = direct(nxt, cost, queries)
    assert type(result) is tuple and len(result) == len(queries)
    if expected is not None:
        assert result == expected
    schedule = tuple(zip(nxt, (60 + delta for delta in cost)))
    for (current, length), answer in zip(queries, result):
        assert type(answer) is tuple and len(answer) == 2
        assert all(type(x) is int for x in answer)
        remaining = length
        elapsed = 0
        while remaining:
            current, seconds = schedule[current]
            elapsed += seconds
            remaining -= 1
        assert answer == (current, elapsed - 60 * length)


def check():
    # From clip zero, 48 + 68 + 57 seconds leave the next cue seven
    # seconds early. The zero-step and duplicate requests retain their slots.
    verify(((2, 2, 3, 2, 4), (-12, 6, 8, -3, -7),
            ((0, 3), (1, 2), (3, 0), (4, 3), (0, 3))),
           ((2, -7), (3, 14), (3, 0), (4, -21), (2, -7)))
    for seed in (-27, 0, 1, 7, 243, 2**75 + 15):
        for n, m in ((1, 9), (2, 1), (3, 0), (6, 12), (18, 15),
                     (36, 7), (75, 19), (132, 30), (255, 23)):
            baseline = None
            for horizon in (0, 1, 4, 17, 32):
                case = generate(seed, n, m, horizon)
                fixed = schema(case, n, m, horizon)
                assert case == generate(seed, n, m, horizon)
                if baseline is None:
                    baseline = fixed
                assert fixed == baseline
                verify(case)
            large = generate(seed, n, m, 10**15)
            assert schema(large, n, m, 10**15) == baseline
            assert large == generate(seed, n, m, 10**15)
    left = generate(12, 512, 250, 10**15)
    right = generate(13, 512, 250, 10**15)
    assert all(a != b for a, b in zip(left, right))
    for case in (left, right):
        links, costs, starts = schema(case, 512, 250, 10**15)
        assert min(costs) < 0 < max(costs)
        assert 1 < len(set(links)) < len(links)
        assert 1 < len(set(starts)) < len(starts)
        assert len({steps for _, steps in case[2]}) > 1


if __name__ == "__main__":
    check()
