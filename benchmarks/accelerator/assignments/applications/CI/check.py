"""Compare the literal step with complete frames and a possible last pair."""

import ast
import builtins
from inspect import getsource
import keyword
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import NAMES, SOURCE, direct, generate


def syntax():
    assert type(NAMES) is tuple and 3 <= len(NAMES) == len(set(NAMES)) <= 8
    for name in NAMES:
        assert re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", name)
        assert not keyword.iskeyword(name) and not keyword.issoftkeyword(name)
        assert name not in vars(builtins)
    assert type(SOURCE) is str and len(SOURCE) <= 1024
    assert re.fullmatch(r"[A-Za-z0-9_ (),+*=\n-]+", SOURCE)
    lines = SOURCE.split("\n")
    assert 1 <= len(lines) <= 12 and all(s and s == s.lstrip() for s in lines)
    parsed = ast.parse(SOURCE)
    assert sum(1 for _ in ast.walk(parsed)) <= 200
    assert {x.id for x in ast.walk(parsed) if isinstance(x, ast.Name)} == set(NAMES)
    function = ast.parse(getsource(direct)).body[0]
    unpack, loop, result = function.body
    assert tuple(x.id for x in unpack.targets[0].elts) == NAMES
    assert isinstance(loop, ast.For) and not loop.orelse
    assert ast.dump(loop.iter) == ast.dump(ast.parse("range(ticks)").body[0].value)
    assert ast.dump(ast.Module(body=loop.body, type_ignores=[])) == ast.dump(parsed)
    assert tuple(x.id for x in result.value.elts) == NAMES


def frame_totals(state, ticks):
    rail, stile, pitch, blade, stock, finished, sawdust = state
    frames, extra = divmod(ticks, 2)
    # The two series of paired lengths each gain pitch per complete frame.
    made = 2 * frames * (rail + stile + (frames - 1) * pitch)
    a = rail + frames * pitch
    b = stile + frames * pitch
    if extra:
        made += 2 * a
        a, b = b, a + pitch
    removed = 2 * ticks * blade
    return a, b, pitch, blade, stock - made - removed, finished + made, sawdust + removed


def check():
    syntax()
    assert direct((300, 700, 20, 3, 1600, 10, 4), 3) == (720, 340, 20, 3, -1058, 2650, 22)
    for seed in range(-4, 20):
        state = generate(seed)
        assert type(state) is tuple and len(state) == len(NAMES)
        assert all(type(x) is int and abs(x) <= 1000000 for x in state)
        assert state == generate(seed)
        for ticks in (0, 1, 2, 3, 4, 7, 12, 21, 64, 101, 255, 400):
            actual = direct(state, ticks)
            assert type(actual) is tuple and all(type(x) is int for x in actual)
            assert actual == frame_totals(state, ticks), (seed, ticks)
            assert sum(actual[4:]) == sum(state[4:])
        assert state == generate(seed)

    # The closed form is linear. Its values on unit vectors are the
    # columns of the composed matrix, with zero translation.
    d = len(NAMES)
    for horizon in (10**15 - 1, 10**15):
        zero = (0,) * d
        assert frame_totals(zero, horizon) == zero
        for i in range(d):
            basis = tuple(int(i == j) for j in range(d))
            column = frame_totals(basis, horizon)
            assert max(abs(x).bit_length() for x in column) <= 100
            assert direct(frame_totals(basis, horizon - 1), 1) == column
        state = generate(190)
        split = horizon // 3
        total = frame_totals(state, horizon)
        assert frame_totals(frame_totals(state, split), horizon - split) == total
        assert max(abs(x).bit_length() for x in total) <= 120


if __name__ == "__main__":
    check()
