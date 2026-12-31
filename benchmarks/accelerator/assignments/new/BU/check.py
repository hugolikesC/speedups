"""Check the fixed source and forecast positions by counting contributions."""

import ast
from itertools import accumulate
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import workload


def check_body():
    source = workload.SOURCE
    assert source.isascii() and len(source) <= 1024
    assert 1 <= len(source.splitlines()) <= 12
    tree = ast.parse(Path(workload.__file__).read_text(encoding="ascii"))
    direct, = (f for f in tree.body if isinstance(f, ast.FunctionDef) and f.name == "direct")
    unpack, loop, result = direct.body[-3:]
    assert tuple(v.id for v in unpack.targets[0].elts) == workload.NAMES
    assert tuple(v.id for v in result.value.elts) == workload.NAMES
    assert isinstance(loop, ast.For) and not loop.orelse
    assert ast.dump(loop.iter) == ast.dump(ast.parse("range(ticks)").body[0].value)
    actual = ast.Module(body=loop.body, type_ignores=[])
    assert ast.dump(ast.parse(source)) == ast.dump(actual)


def by_contribution(state, ticks):
    last, total, picks = state[:3]
    moves = state[3:]
    # A move occurring at tick j shifts all ticks from j through the end.
    # Its successive contributions shorten by five observations each time.
    total += ticks * last
    for i, move in enumerate(moves):
        count = (ticks + 4 - i) // 5
        weight = count * (ticks - i) - 5 * count * (count - 1) // 2
        last += count * move
        total += weight * move
    r = ticks % 5
    return (last, total, picks + ticks) + moves[r:] + moves[:r]


def check_log(state):
    assert type(state) is tuple and len(state) == len(workload.NAMES) == 8
    assert all(type(v) is int and abs(v) <= 1000000 for v in state)
    last, total, picks = state[:3]
    positions = tuple(accumulate(state[3:], initial=last))[1:]
    assert positions[-1] == last and len(set(positions)) == 5
    assert all(0 < p <= 5760 for p in positions)
    a, b, c, d, e = sorted(positions)
    route = (a, c, e, d, b)
    assert 1 <= picks <= 160
    assert total == sum(route[j % 5] for j in range(picks))
    assert positions == tuple(route[(picks + j) % 5] for j in range(5))
    return positions


def check():
    check_body()
    phases = set()
    small = 0
    for seed in range(-12, 52):
        state = workload.generate(seed)
        assert state == workload.generate(seed)
        positions = check_log(state)
        phases.add(state[2] % 5)
        for ticks in (0, 1, 2, 3, 4, 5, 6, 14, 31, 103):
            got = workload.direct(state, ticks)
            assert type(got) is tuple and all(type(x) is int for x in got)
            assert got == by_contribution(state, ticks), (seed, ticks)
            small += 1
        # At long horizons compare two closed calculations, never a long loop.
        for ticks in (10**15 - 1, 10**15):
            laps, partial = divmod(ticks, 5)
            total = state[1] + laps * sum(positions) + sum(positions[:partial])
            moves = state[3:]
            expected = (positions[partial - 1], total, state[2] + ticks)
            expected += moves[partial:] + moves[:partial]
            assert by_contribution(state, ticks) == expected
    assert phases == set(range(5))

    # Basis inputs need not trace a closed route. Check their coefficients too.
    vectors = [(0,) * 8] + [tuple(int(i == j) for i in range(8)) for j in range(8)]
    for vector in vectors:
        for ticks in (0, 1, 4, 5, 17, 62):
            assert workload.direct(vector, ticks) == by_contribution(vector, ticks)
    origin = by_contribution(vectors[0], 10**15)
    for unit in vectors[1:]:
        values = by_contribution(unit, 10**15)
        assert all(abs(x - y).bit_length() <= 99 for x, y in zip(values, origin))
    print(small, "small forecasts, all phases, long formulas and basis checks passed")


if __name__ == "__main__":
    check()
