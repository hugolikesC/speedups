"""Check the step syntax and independently bound individual panorama frames."""

import ast
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from workload import NAMES, SOURCE, direct, generate


def check_syntax():
    tree = ast.parse((HERE / "workload.py").read_text(encoding="ascii"))
    function, = (f for f in tree.body if isinstance(f, ast.FunctionDef) and f.name == "direct")
    unpack, loop, result = function.body
    assert tuple(v.id for v in unpack.targets[0].elts) == NAMES
    assert isinstance(loop, ast.For) and not loop.orelse
    assert ast.dump(loop.iter) == ast.dump(ast.parse("range(ticks)", mode="eval").body)
    assert tuple(v.id for v in result.value.elts) == NAMES
    assert len(set(NAMES)) == len(NAMES) == 8
    assert SOURCE.isascii() and len(SOURCE) <= 1024
    assert ast.dump(ast.Module(body=loop.body, type_ignores=[])) == ast.dump(ast.parse(SOURCE))


def envelope(state, indices):
    left, top, right, bottom, cx, cy, rx, ry = state
    boxes = []
    for row in indices:
        for col in indices:
            x = col * cx + row * rx
            y = col * cy + row * ry
            boxes.append((left + x, top + y, right + x, bottom + y))
    west, north, east, south = zip(*boxes)
    return (min(west), min(north), max(east), max(south), cx, cy, rx, ry)


def check():
    check_syntax()
    states = [
        (0, 0, 100, 80, 75, 0, 0, 60),
        (25, 30, 125, 70, 75, 3, 0, 25),
        (-99, -75, -9, -5, 55, 0, -5, 49),
        (-70, 80, 50, 160, 75, 4, -6, 60),
    ]
    for seed in range(-12, 12):
        state = generate(seed)
        assert type(state) is tuple and len(state) == len(NAMES)
        assert all(type(v) is int and abs(v) <= 1_000_000 for v in state)
        assert generate(seed) == state
        lft, top, right, bottom, cx, cy, rx, ry = state
        assert 0 <= -rx < cx < right - lft
        assert 0 <= cy < ry < bottom - top
        states.append(state)

    comparisons = 0
    for state in states:
        for rings in range(9):
            actual = direct(state, rings)
            assert type(actual) is tuple and all(type(v) is int for v in actual)
            assert actual == envelope(state, range(-rings, rings + 1)), (state, rings)
            comparisons += 1

        # A linear coordinate on a square attains its extrema at corners.
        # Only four positions are examined at each large radius.
        horizon = 10**15
        part = horizon // 3
        rest = horizon - part
        whole = envelope(state, (-horizon, horizon))
        split = envelope(envelope(state, (-part, part)), (-rest, rest))
        assert whole == split and max(map(abs, whole)) < 2**71
    print(f"Matching syntax trees and {comparisons} frame enumeration checks")


if __name__ == "__main__":
    check()
