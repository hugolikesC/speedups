"""Check source correspondence, encoder totals and large affine powers."""

import ast
import builtins
import keyword
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import NAMES, SOURCE, direct, generate


def check_body():
    assert type(NAMES) is tuple and 3 <= len(NAMES) == len(set(NAMES)) <= 8
    for name in NAMES:
        assert name.isascii() and name[0].isalpha() and name.isidentifier()
        assert not keyword.iskeyword(name) and not keyword.issoftkeyword(name)
        assert name not in vars(builtins)
    assert SOURCE.isascii() and len(SOURCE) <= 1024
    assert all(c.isalnum() or c in "_ (),+-*=\n" for c in SOURCE)
    assert 1 <= len(SOURCE.split("\n")) <= 12
    assert all(line and line == line.strip() for line in SOURCE.split("\n"))
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    fn, = (node for node in module.body if isinstance(node, ast.FunctionDef)
           and node.name == "direct")
    unpack, = (node for node in fn.body if isinstance(node, ast.Assign))
    loop, = (node for node in fn.body if isinstance(node, ast.For))
    assert tuple(v.id for v in unpack.targets[0].elts) == NAMES
    assert tuple(v.id for v in fn.body[-1].value.elts) == NAMES
    assert ast.dump(loop.iter) == ast.dump(ast.parse("range(ticks)", mode="eval").body)
    literal = ast.Module(body=loop.body, type_ignores=[])
    assert ast.dump(literal) == ast.dump(ast.parse(SOURCE))
    assert {v.id for v in ast.walk(literal) if isinstance(v, ast.Name)} == set(NAMES)


def predicted(state, ticks):
    if ticks == 0:
        return state
    drive, idle, first, second, steady, _, _ = state
    drive += ((ticks + 1) // 2) * first + (ticks // 2) * second
    idle += ticks * steady
    phases = (second, first) if ticks % 2 else (first, second)
    return drive, idle, *phases, steady, idle * 250, drive * 200 - idle * 250


def multiply(left, right):
    cols = tuple(zip(*right))
    return tuple(tuple(sum(a*b for a, b in zip(row, col)) for col in cols) for row in left)


def long_check(states):
    # Recover a linear map from literal one-step responses to basis states.
    d = len(NAMES)
    identity = tuple(tuple(int(i == j) for j in range(d)) for i in range(d))
    assert direct((0,) * d, 1) == (0,) * d
    step = tuple(zip(*(direct(unit, 1) for unit in identity)))
    for ticks in (10**15 - 1, 10**15):
        base = step
        combined = identity
        left = ticks
        while left:
            if left & 1:
                combined = multiply(base, combined)
            left //= 2
            if left:
                base = multiply(base, base)
        assert max(abs(x) for row in combined for x in row) <= 250 * ticks
        for state in states:
            vector = tuple((x,) for x in state)
            answer = tuple(row[0] for row in multiply(combined, vector))
            assert answer == predicted(state, ticks)
            assert all(v.bit_length() <= 4096 for v in answer)


def main():
    check_body()
    assert direct((0, 0, 25, 26, 20, 0, 0), 2) == (51, 40, 25, 26, 20, 10000, 200)
    states = []
    for seed in range(-12, 52):
        state = generate(seed)
        assert state == generate(seed) and type(state) is tuple and len(state) == len(NAMES)
        assert all(type(v) is int and abs(v) <= 1000000 for v in state)
        assert state[5] == 250 * state[1] and state[6] == 200 * state[0] - state[5]
        states.append(state)
    assert any(s[2] != s[3] for s in states)
    assert min(s[4] for s in states) < 0 < max(s[4] for s in states)
    # Inconsistent initial displays are left untouched only at zero ticks.
    states.extend(((0, 0, 0, 0, 0, -800, 3),
                   (1000000, -1000000, 1000000, -1000000, 1000000, -1, 1)))
    count = 0
    for state in states:
        for ticks in (0, 1, 2, 3, 6, 17, 30, 49, 100, 127):
            result = direct(state, ticks)
            assert type(result) is tuple and all(type(v) is int for v in result)
            assert result == predicted(state, ticks)
            count += 1
    long_check(states)
    print("Verified source correspondence,", count, "literal runs and", 2*len(states), "long powers.")


if __name__ == "__main__":
    main()
