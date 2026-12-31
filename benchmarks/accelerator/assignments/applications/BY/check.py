"""Check the literal ledger step without executing the source string."""

import ast
import builtins
import keyword
from math import comb
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import NAMES, SOURCE, direct, generate


def check_body():
    assert type(NAMES) is tuple and 3 <= len(NAMES) == len(set(NAMES)) <= 8
    for name in NAMES:
        assert name.isascii() and name.isidentifier() and name[0].isalpha()
        assert not keyword.iskeyword(name) and not keyword.issoftkeyword(name)
        assert name not in vars(builtins)
    assert SOURCE.isascii() and len(SOURCE) <= 1024
    assert all(c.isalnum() or c in "_ (),+-*=\n" for c in SOURCE)
    lines = SOURCE.split("\n")
    assert all(line and line == line.strip() for line in lines)
    body = ast.parse(SOURCE).body
    assert 1 <= len(body) == len(lines) <= 12
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    fn = next(x for x in module.body if isinstance(x, ast.FunctionDef) and x.name == "direct")
    unpack, loop, result = fn.body
    assert tuple(x.id for x in unpack.targets[0].elts) == NAMES
    assert unpack.value.id == "state"
    assert isinstance(loop, ast.For) and not loop.orelse
    assert loop.iter.func.id == "range" and len(loop.iter.args) == 1
    assert loop.iter.args[0].id == "ticks"
    assert [ast.dump(stmt) for stmt in loop.body] == [ast.dump(stmt) for stmt in body]
    assert tuple(x.id for x in result.value.elts) == NAMES


def by_batch(state, months):
    if months == 0:
        return state
    desks, pending, stock, occupancy, cents = state
    # Batch i contains 24*(desks+i) cartons and is stored for months-i
    # months. The opening pending batch spends the full interval in storage.
    received = 24 * (months * desks + comb(months + 1, 2))
    last = 24 * (desks + months)
    added = months * (stock + pending) + 24 * (
        desks * comb(months, 2) + comb(months + 1, 3)
    )
    return (
        desks + months,
        last,
        stock + pending + received - last,
        occupancy + added,
        cents + 75 * received + 8 * added,
    )


def small():
    # Thirteen pending cartons join 120 in storage while 72 new ones arrive.
    start = (2, 13, 120, 240, 2895)
    assert direct(start, 1) == (3, 72, 133, 373, 9359)
    assert direct(start, 2) == (4, 96, 205, 578, 18199)
    trials = 0
    for seed in range(-22, 26):
        state = generate(seed)
        assert type(state) is tuple and len(state) == len(NAMES)
        assert all(type(v) is int and 0 <= v <= 1000000 for v in state)
        assert state == generate(seed)
        for ticks in (0, 1, 2, 3, 5, 12, 21, 40):
            actual = direct(state, ticks)
            assert type(actual) is tuple and all(type(v) is int for v in actual)
            assert actual == by_batch(state, ticks), (seed, ticks)
            trials += 1
    return trials


def multiply(left, right):
    columns = tuple(zip(*right))
    return tuple(
        tuple(sum(a * b for a, b in zip(row, col)) for col in columns)
        for row in left
    )


def large():
    # Independently derived one-month coefficients with a constant coordinate.
    power = (
        (1, 0, 0, 0, 0, 1),
        (24, 0, 0, 0, 0, 24),
        (0, 1, 1, 0, 0, 0),
        (0, 1, 1, 1, 0, 0),
        (1800, 8, 8, 0, 1, 1800),
        (0, 0, 0, 0, 0, 1),
    )
    result = tuple(tuple(int(i == j) for j in range(6)) for i in range(6))
    ticks = 10**15
    remaining = ticks
    while remaining:
        if remaining & 1:
            result = multiply(result, power)
        remaining //= 2
        if remaining:
            power = multiply(power, power)
    # All coefficients are nonnegative. Starting every field at the permitted
    # maximum bounds every generated ledger. From month one onward the
    # counters and affine coefficients are nondecreasing.
    assert all(0 <= v and v.bit_length() <= 160 for row in result for v in row)
    for state in (generate(0), generate(-909), (1000000,) * len(NAMES)):
        vector = state + (1,)
        final = tuple(sum(a * b for a, b in zip(row, vector)) for row in result)
        assert final == by_batch(state, ticks) + (1,)
        assert max(v.bit_length() for v in final) <= 160


if __name__ == "__main__":
    check_body()
    trials = small()
    large()
    print("Verified source identity,", trials, "small cases and large affine composition")
