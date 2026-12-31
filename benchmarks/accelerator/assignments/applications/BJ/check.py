"""Verify the written assignments and compare independent clearance sums."""

import ast
import builtins
import keyword
from math import comb
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from workload import NAMES, SOURCE, direct, generate


def check_source():
    assert type(NAMES) is tuple and 3 <= len(NAMES) <= 8
    assert len(set(NAMES)) == len(NAMES)
    for name in NAMES:
        assert name.isascii() and name.isidentifier() and name[0].isalpha()
        assert not keyword.iskeyword(name) and not keyword.issoftkeyword(name)
        assert not hasattr(builtins, name)
    assert SOURCE.isascii() and len(SOURCE) <= 1024
    assert all(c.isalnum() or c in "_ (),+-*=\n" for c in SOURCE)
    lines = SOURCE.split("\n")
    assert 1 <= len(lines) <= 12
    assert all(line and line == line.strip() for line in lines)

    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    function, = (f for f in module.body if isinstance(f, ast.FunctionDef) and f.name == "direct")
    unpack, loop, result = function.body
    assert isinstance(unpack, ast.Assign) and unpack.value.id == "state"
    assert tuple(v.id for v in unpack.targets[0].elts) == NAMES
    assert isinstance(loop, ast.For) and not loop.orelse
    assert loop.iter.func.id == "range" and not loop.iter.keywords
    assert len(loop.iter.args) == 1 and loop.iter.args[0].id == "ticks"
    assert isinstance(result, ast.Return) and tuple(v.id for v in result.value.elts) == NAMES
    body = ast.parse(SOURCE).body
    assert [ast.dump(s) for s in body] == [ast.dump(s) for s in loop.body]


def by_clearance(state, ticks):
    left, right, shift, spread, ramp, half, lsum, rsum = state
    # Both clearance sequences have the same second difference, the ramp.
    initial_l = -half - left
    initial_r = right - half
    delta_l = spread - shift
    delta_r = spread + shift
    bend = comb(ticks, 2) * ramp
    left_gap = initial_l + ticks * delta_l + bend
    right_gap = initial_r + ticks * delta_r + bend
    # Sum the post-move readings at ticks 1 through ticks.
    triangle = comb(ticks + 1, 2)
    accumulated_bend = comb(ticks + 1, 3) * ramp
    return (
        -half - left_gap,
        half + right_gap,
        shift,
        spread + ticks * ramp,
        ramp,
        half,
        lsum + ticks * initial_l + triangle * delta_l + accumulated_bend,
        rsum + ticks * initial_r + triangle * delta_r + accumulated_bend,
    )


def check_small():
    # Two moves use spreads 3 and 5. The left gaps are 4 and 8, the
    # right gaps 9 and 15. The next move would use spread 7.
    hand = (-102, 105, 1, 3, 2, 100, 0, 0)
    assert direct(hand, 2) == (-108, 115, 1, 7, 2, 100, 12, 24)
    trials = 0
    for seed in range(-13, 27):
        state = generate(seed)
        assert type(state) is tuple and len(state) == len(NAMES)
        assert state == generate(seed)
        assert all(type(value) is int and abs(value) <= 1000000 for value in state)
        for ticks in (0, 1, 2, 3, 6, 11, 23, 47):
            expected = by_clearance(state, ticks)
            got = direct(state, ticks)
            assert type(got) is tuple and all(type(x) is int for x in got)
            assert got == expected, (seed, ticks, got, expected)
            split = ticks // 2
            assert direct(direct(state, split), ticks - split) == expected
            trials += 1
    return trials


def check_growth():
    # Sample the zero state and all unit vectors to check every column of
    # the affine map. Each output is polynomial in ticks of degree at most 3.
    n = len(NAMES)
    horizon = 10**15
    for column in range(-1, n):
        state = tuple(int(i == column) for i in range(n))
        samples = [direct(state, ticks) for ticks in range(4)]
        predicted = []
        for values in zip(*samples):
            value = 0
            for order in range(4):
                value += values[0] * comb(horizon, order)
                values = [b - a for a, b in zip(values, values[1:])]
            predicted.append(value)
        assert tuple(predicted) == by_clearance(state, horizon)
        assert max(abs(v).bit_length() for v in predicted) <= 150
        if column == -1:
            assert not any(predicted)


if __name__ == "__main__":
    check_source()
    trials = check_small()
    check_growth()
    print(f"Verified source identity, {trials} small passes and all affine columns at 10**15 ticks")
