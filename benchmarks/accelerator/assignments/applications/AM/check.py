"""Verify literal syntax and compute seating independently by row pairs."""

import ast
import builtins
import keyword
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import NAMES, SOURCE, direct, generate


def check_body():
    assert type(NAMES) is tuple and 3 <= len(NAMES) <= 8
    assert len(set(NAMES)) == len(NAMES)
    for name in NAMES:
        assert name.isascii() and name.isidentifier() and name[0].isalpha()
        assert not keyword.iskeyword(name) and not keyword.issoftkeyword(name)
        assert name not in vars(builtins)
    assert type(SOURCE) is str and SOURCE.isascii() and len(SOURCE) <= 1024
    assert all(c.isalnum() or c in '_ (),+-*=\n' for c in SOURCE)
    lines = SOURCE.split('\n')
    assert 1 <= len(lines) <= 12 and all(line and line == line.lstrip() for line in lines)
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    func, = (node for node in module.body
             if isinstance(node, ast.FunctionDef) and node.name == 'direct')
    unpack, loop, result = func.body
    assert isinstance(loop, ast.For)
    assert ast.dump(loop.iter) == ast.dump(ast.parse("range(ticks)").body[0].value)
    assert ast.dump(ast.Module(body=loop.body, type_ignores=[])) == ast.dump(ast.parse(SOURCE))
    assert tuple(node.id for node in unpack.targets[0].elts) == NAMES
    assert tuple(node.id for node in result.value.elts) == NAMES


def pairs(state, ticks):
    a, b, g, h, old_a, old_b = state
    complete, odd = divmod(ticks, 2)
    growth = g + h
    # Every pair begins growth seats wider per wing than its predecessor.
    shared = growth * complete * (complete - 1)
    left_total = old_a + complete * (2*a + g) + shared
    right_total = old_b + complete * (2*b + h) + shared
    left_next = a + complete * growth
    right_next = b + complete * growth
    if odd:
        return (left_next + g, right_next + h, h, g,
                left_total + left_next, right_total + right_next)
    return left_next, right_next, g, h, left_total, right_total


def validate(state):
    assert type(state) is tuple and len(state) == len(NAMES)
    assert all(type(x) is int and abs(x) <= 1000000 for x in state)


def main():
    check_body()
    # The first three rows have left counts 7, 8, 8 and right counts 6, 6, 7.
    assert direct((7, 6, 1, 0, 0, 0), 3) == (9, 7, 0, 1, 23, 19)
    growth_pairs = set()
    for seed in range(40):
        state = generate(seed)
        validate(state)
        assert state == generate(seed)
        growth_pairs.add(state[2:4])
        for ticks in (0, 1, 2, 3, 6, 9, 18, 37, 64):
            result = direct(state, ticks)
            validate(result)
            assert result == pairs(state, ticks)
        # Only the independent formula is used for large tick counts.
        for end in (10**15 - 1, 10**15):
            mid = 10**14 + 13
            final = pairs(state, end)
            assert final == pairs(pairs(state, mid), end - mid)
            assert max(x.bit_length() for x in final) <= 101
    assert growth_pairs == {(1, 0), (0, 1), (1, 2), (2, 1)}
    for i in range(len(NAMES)):
        basis = tuple(int(i == j) for j in range(len(NAMES)))
        for ticks in (1, 2, 11, 26):
            assert direct(basis, ticks) == pairs(basis, ticks)
        for ticks in (10**15 - 1, 10**15):
            assert max(x.bit_length() for x in pairs(basis, ticks)) <= 99
    print("Verified literal syntax, 360 schedules, a hand example and growth bounds")


if __name__ == "__main__":
    main()
