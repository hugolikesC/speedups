"""Validate syntax and tally each delivery phase independently."""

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
        assert re.fullmatch("[A-Za-z][A-Za-z0-9_]*", name)
        assert name not in vars(builtins)
        assert not keyword.iskeyword(name) and not keyword.issoftkeyword(name)
    assert type(SOURCE) is str and len(SOURCE) <= 1024
    assert re.fullmatch(r"[A-Za-z0-9_ +,=\n-]+", SOURCE)
    lines = SOURCE.split("\n")
    assert 1 <= len(lines) <= 12 and all(s and s == s.lstrip() for s in lines)
    tree = ast.parse(SOURCE)
    assert len(list(ast.walk(tree))) <= 200
    assert {node.id for node in ast.walk(tree) if isinstance(node, ast.Name)} == set(NAMES)
    fn = ast.parse(getsource(direct)).body[0]
    initial, loop, final = fn.body
    assert tuple(t.id for t in initial.targets[0].elts) == NAMES
    assert isinstance(loop, ast.For) and not loop.orelse
    assert ast.dump(loop.iter) == ast.dump(ast.parse("range(ticks)").body[0].value)
    assert ast.dump(ast.Module(body=loop.body, type_ignores=[])) == ast.dump(tree)
    assert tuple(t.id for t in final.value.elts) == NAMES


def tally(state, ticks):
    opening, receipt, released, nights, limit, *route = state
    closing = opening - ticks * limit
    # Each daily release removes its pallets from every subsequent close,
    # including the release day. Deliveries add their own remaining nights.
    nights += opening * ticks - limit * (ticks * (ticks + 1) // 2)
    for offset, load in enumerate(route):
        count = (ticks + 2 - offset) // 3
        receipt += count * load
        closing += count * load
        nights += load * (count * (ticks - offset) - 3 * count * (count - 1) // 2)
    phase = ticks % 3
    return (closing, receipt, released + ticks * limit, nights, limit,
            *route[phase:], *route[:phase])


def check():
    syntax()
    example = (40, 120, 80, 7, 20, 15, 21, 27)
    assert direct(example, 4) == (38, 198, 160, 159, 20, 21, 27, 15)
    steady = (40, 120, 80, 0, 20, 15, 21, 24)
    assert direct(steady, 30) == (40, 720, 680, 1110, 20, 15, 21, 24)
    for seed in range(-3, 22):
        state = generate(seed)
        assert type(state) is tuple and len(state) == len(NAMES)
        assert all(type(x) is int and abs(x) <= 1000000 for x in state)
        assert state == generate(seed)
        assert state[0] >= 2 * state[4] and sum(state[5:]) >= 3 * state[4]
        for ticks in (0, 1, 2, 3, 4, 5, 8, 12, 19, 37, 63, 121):
            value = direct(state, ticks)
            assert type(value) is tuple and all(type(x) is int for x in value)
            assert value == tally(state, ticks), (seed, ticks)
            assert value[0] == value[1] - value[2] >= 0
        assert state == generate(seed)

    d = len(NAMES)
    for ticks in (10**15 - 2, 10**15 - 1, 10**15):
        assert tally((0,) * d, ticks) == (0,) * d
        for i in range(d):
            unit = tuple(int(k == i) for k in range(d))
            column = tally(unit, ticks)
            assert max(abs(x).bit_length() for x in column) <= 99
            assert direct(tally(unit, ticks - 1), 1) == column
        split = ticks // 7
        assert tally(tally(example, split), ticks - split) == tally(example, ticks)


if __name__ == "__main__":
    check()
