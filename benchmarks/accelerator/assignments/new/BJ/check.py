"""Check the literal block and compare its loop against batch accounting."""

import ast
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import NAMES, SOURCE, direct, generate


def check_body():
    tree = ast.parse((HERE / "workload.py").read_text(encoding="ascii"))
    (function,) = [
        node for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name == "direct"
    ]
    unpack, loop, result = function.body
    assert isinstance(unpack, ast.Assign) and isinstance(unpack.value, ast.Name)
    assert unpack.value.id == "state"
    assert tuple(field.id for field in unpack.targets[0].elts) == NAMES
    assert isinstance(loop, ast.For) and not loop.orelse
    assert isinstance(loop.iter, ast.Call) and not loop.iter.keywords
    assert isinstance(loop.iter.func, ast.Name) and loop.iter.func.id == "range"
    (limit,) = loop.iter.args
    assert isinstance(limit, ast.Name) and limit.id == "ticks"
    assert isinstance(result, ast.Return)
    assert tuple(field.id for field in result.value.elts) == NAMES
    body = ast.Module(body=loop.body, type_ignores=[])
    assert ast.dump(body) == ast.dump(ast.parse(SOURCE))


def accounting(state, ticks):
    # In each pair of steady intervals the belt receives two lots from
    # each lane. The first interval may have an incomplete opening lot.
    opening, outgoing, a, b, sent, elapsed = state
    if ticks == 0:
        return state
    if ticks % 2:
        hopper = b
        pocket = opening + a if ticks == 1 else 2 * a
        lanes = (b, a)
    else:
        hopper = a
        pocket = 2 * b
        lanes = (a, b)

    # Count departures by conservation, independently of the exit counter.
    arrivals = ticks * (a + b)
    departures = opening + outgoing + arrivals - hopper - pocket
    # The first interval holds opening + a + b. Even intervals carry a
    # single A and two Bs. Later odd intervals reverse those proportions.
    occupancy = opening + a + b
    occupancy += (ticks // 2) * (a + 2 * b)
    occupancy += ((ticks - 1) // 2) * (2 * a + b)
    return hopper, pocket, *lanes, sent + departures, elapsed + 6 * occupancy


def compare(state, ticks):
    got = direct(state, ticks)
    want = accounting(state, ticks)
    assert type(got) is tuple and len(got) == len(NAMES)
    assert all(type(value) is int for value in got)
    assert got == want, (state, ticks, got, want)


def check_long_bounds():
    # Recover coefficients from the closed formula at both extreme parities.
    # No long sequence is traversed here.
    d = len(NAMES)
    for ticks in (10**15 - 1, 10**15):
        assert accounting((0,) * d, ticks) == (0,) * d
        for j in range(d):
            basis = tuple(int(i == j) for i in range(d))
            column = accounting(basis, ticks)
            assert max(map(abs, column)) <= 12 * ticks + 6
            assert all(value.bit_length() < 4096 for value in column)


def main():
    check_body()
    horizons = (0, 1, 2, 3, 4, 5, 8, 13, 24, 31, 64, 101)
    count = 0
    for seed in range(-10, 14):
        state = generate(seed)
        assert type(state) is tuple and len(state) == len(NAMES) == 6
        assert state == generate(seed)
        assert all(type(v) is int and 0 <= v <= 1_000_000 for v in state)
        hopper, pocket, a, b, sent, elapsed = state
        assert 1 <= a <= 8 and 1 <= b <= 8
        assert hopper <= a and pocket <= 2 * b and sent == elapsed == 0
        for ticks in horizons:
            compare(state, ticks)
            count += 1
    for state in ((0, 0, 1, 8, 47, 312), (8, 2, 8, 1, 5, 78), (4, 8, 4, 4, 0, 0)):
        for ticks in horizons:
            compare(state, ticks)
            count += 1
    check_long_bounds()
    print(f"Matched the source block and {count} small accounting examples.")


if __name__ == "__main__":
    main()
