"""Check the stage against the four absolute corners of its projected square."""

import ast
import inspect
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import NAMES, SOURCE, direct, generate


def check_source():
    assert type(NAMES) is tuple and 3 <= len(NAMES) == len(set(NAMES)) <= 8
    assert SOURCE.isascii() and len(SOURCE) <= 1024
    assert 1 <= len(SOURCE.splitlines()) <= 12
    function, = ast.parse(inspect.getsource(direct)).body
    unpack, loop, result = function.body
    assert tuple(item.id for item in unpack.targets[0].elts) == NAMES
    assert tuple(item.id for item in result.value.elts) == NAMES
    assert isinstance(loop, ast.For) and not loop.orelse
    assert loop.iter.func.id == "range" and len(loop.iter.args) == 1
    assert loop.iter.args[0].id == "ticks"
    body = ast.Module(body=loop.body, type_ignores=[])
    assert ast.dump(body) == ast.dump(ast.parse(SOURCE))


def corner(state, ticks):
    x, y, z, u, v = state
    datum = z - 2 * x + y
    points = ((x, y), (x + u, y + v), (x + u - v, y + v + u), (x - v, y + u))
    a, b = points[ticks % 4]
    c, d = points[(ticks + 1) % 4]
    return a, b, datum + 2 * a - b, c - a, d - b


def main():
    check_source()
    start = (0, 0, 2500, 3, 4)
    assert direct(start, 1) == (3, 4, 2502, -4, 3)
    assert direct(start, 2) == (-1, 7, 2491, -3, -4)
    for seed in range(-90, 150):
        state = generate(seed)
        assert type(state) is tuple and state == generate(seed)
        assert len(state) == len(NAMES) and state[3:] != (0, 0)
        assert all(type(v) is int and abs(v) <= 1000000 for v in state)
        ticks = (seed + 90) % 65
        actual = direct(state, ticks)
        assert type(actual) is tuple and all(type(v) is int for v in actual)
        assert actual == corner(state, ticks)
        assert direct(state, 4) == state
        assert direct(state, 0) == state

    # The update is linear. Check the four-step identity and coefficient
    # bound on the zero vector and every basis vector.
    for i in range(len(NAMES) + 1):
        basis = tuple(int(i == j) for j in range(len(NAMES)))
        assert direct(basis, 4) == basis
        for count in range(4):
            result = direct(basis, count)
            assert result == corner(basis, count)
            assert max(abs(v) for v in result) <= 3
    print("Checked the source, two hand positions, 240 fixtures and all basis vectors.")


if __name__ == "__main__":
    main()
