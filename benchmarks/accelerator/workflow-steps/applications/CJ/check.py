"""Check shape, forecast invariance and exact signed movement."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def literal_paths(nxt, cost, queries):
    # Build the phase paths first. Only the states before the final one
    # have contributed a movement to the forecast.
    answers = []
    for start, steps in queries:
        path = [start]
        while len(path) <= steps:
            path.append(nxt[path[-1]])
        answers.append((path[-1], sum(cost[x] for x in path[:-1])))
    return tuple(answers)


def check_printers(nxt, cost):
    lengths = (76, 102, 152, 203)
    n = len(nxt)
    if n < 3:
        assert nxt == ((0,) if n == 1 else (1, 0))
        assert sum(cost) in lengths
        return
    base = 0
    while base < n:
        last = base
        while nxt[last] == last + 1:
            last += 1
        assert nxt[last] == base
        align = last + 1
        assert (align - base) % 3 == 0
        expected = 0
        for phase in range(base, align, 3):
            length, advance, retract = cost[phase:phase + 3]
            assert length in lengths and 6 <= advance <= 16 and retract == -advance
            assert advance == cost[base + 1]
            expected += length
        assert sum(cost[base:align]) == expected
        if align == n:
            assert n == 3
            break
        assert nxt[align] == base and 3 <= cost[align] <= 18
        end = align + 1
        while end < n and nxt[end] == align:
            end += 1
        assert 1 <= end - align <= 4
        for movement, (low, high) in zip(cost[align + 1:end], ((70, 140), (20, 60), (0, 0))):
            assert low <= movement <= high
        base = end


def validate(payload, n, m, horizon):
    assert type(payload) is tuple and len(payload) == 3
    nxt, cost, queries = payload
    assert all(type(items) is tuple for items in payload)
    assert len(nxt) == len(cost) == n and len(queries) == m
    assert all(type(x) is int and 0 <= x < n for x in nxt)
    assert all(type(x) is int and -1000000 <= x <= 1000000 for x in cost)
    for query in queries:
        assert type(query) is tuple and len(query) == 2
        start, steps = query
        assert type(start) is int and 0 <= start < n
        assert type(steps) is int and horizon // 2 <= steps <= horizon
    assert not m or queries[0][1] == horizon
    check_printers(nxt, cost)


def fixed_inputs(payload):
    nxt, cost, queries = payload
    return nxt, cost, tuple(start for start, _ in queries)


def check():
    # Roll change and alignment use 87 mm. A complete label adds 102 mm.
    hand = ((1, 2, 0, 0, 3, 3, 3), (102, 12, -12, 7, 80, 30, 0),
            ((4, 5), (2, 1), (0, 3), (6, 4), (3, 0), (4, 5), (5, 2)))
    expected = ((0, 189), (0, -12), (0, 102), (2, 121), (3, 0), (0, 189), (0, 37))
    check_printers(*hand[:2])
    assert direct(*hand) == expected == literal_paths(*hand)

    for seed in (-100, 0, 1, 8, 115, 2027):
        for n in (1, 2, 3, 4, 5, 6, 7, 8, 13, 25, 59, 99, 143):
            for m, horizon in ((0, 9), (1, 0), (12, 1), (16, 15), (9, 101)):
                data = generate(seed, n, m, horizon)
                validate(data, n, m, horizon)
                assert data == generate(seed, n, m, horizon)
                other = generate(seed, n, m, horizon + 22)
                assert fixed_inputs(data) == fixed_inputs(other)
                got = direct(*data)
                assert type(got) is tuple and len(got) == m
                assert all(type(pair) is tuple and len(pair) == 2 and
                           all(type(v) is int for v in pair) for pair in got)
                assert got == literal_paths(*data)

    # Large forecasts are generated and inspected without walking them.
    huge = generate(27, 2048, 160, 10**15)
    validate(huge, 2048, 160, 10**15)
    assert fixed_inputs(huge) == fixed_inputs(generate(27, 2048, 160, 0))
    assert len({steps for _, steps in huge[2]}) > 1
    other = generate(28, 2048, 160, 10**15)
    assert all(a != b for a, b in zip(fixed_inputs(huge), fixed_inputs(other)))


if __name__ == "__main__":
    check()
