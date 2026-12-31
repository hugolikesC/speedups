"""Check assignment correspondence, geometry and composed integer bounds."""

import ast
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import NAMES, SOURCE, direct, generate


def check_body():
    assert SOURCE.isascii() and len(SOURCE) <= 1024
    assert len(SOURCE.splitlines()) == 2
    tree = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    function, = (node for node in tree.body
                 if isinstance(node, ast.FunctionDef) and node.name == "direct")
    unpack, loop, result = function.body
    assert isinstance(loop, ast.For)
    assert tuple(x.id for x in unpack.targets[0].elts) == NAMES
    assert tuple(x.id for x in result.value.elts) == NAMES
    body = ast.Module(body=loop.body, type_ignores=[])
    assert ast.dump(body) == ast.dump(ast.parse(SOURCE))


def from_rectangles(width, height, ticks):
    # Size each independent image from its dimensions, including the original.
    areas = [(width + 16*i) * (height + 24*i) for i in range(ticks + 1)]
    return width + 16*ticks, height + 24*ticks, areas[-1], 4*sum(areas)


def coefficients(t):
    # Retained storage sums the areas at indices 1 through t.
    first = t * (t + 1) // 2
    second = t * (t + 1) * (2*t + 1) // 6
    return (
        (1, 0, 0, 0, 16*t),
        (0, 1, 0, 0, 24*t),
        (24*t, 16*t, 1, 0, 384*t*t),
        (96*first, 64*first, 4*t, 1, 1536*second),
    )


def apply_rows(rows, state):
    return tuple(sum(a*b for a, b in zip(row, state + (1,))) for row in rows)


def check():
    check_body()
    assert direct((160, 120, 19200, 76800), 1) == (176, 144, 25344, 178176)
    for seed in range(-8, 25):
        state = generate(seed)
        assert state == generate(seed)
        assert type(state) is tuple and len(state) == len(NAMES)
        assert all(type(x) is int and 0 < x <= 1000000 for x in state)
        for ticks in (0, 1, 2, 3, 6, 9, 17, 32):
            expected = from_rectangles(state[0], state[1], ticks)
            answer = direct(state, ticks)
            assert type(answer) is tuple and all(type(x) is int for x in answer)
            assert answer == expected == apply_rows(coefficients(ticks), state)

    # The entries are nonnegative and nondecreasing for all t >= 0.
    limit = 10**15
    largest = (640, 360, 230400, 921600)
    rows = coefficients(limit)
    assert all(0 <= x < 2**161 for row in rows for x in row)
    final = apply_rows(rows, largest)
    assert all(0 < x < 2**161 for x in final)
    assert final[2] == final[0] * final[1]
    split = limit // 3
    partial = apply_rows(coefficients(split), largest)
    assert final == apply_rows(coefficients(limit - split), partial)


if __name__ == "__main__":
    check()
