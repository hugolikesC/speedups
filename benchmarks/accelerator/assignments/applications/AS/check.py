"""Check the literal body and compare it with a closed rotation formula."""

import ast
import inspect
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import NAMES, SOURCE, direct, generate


def check_body():
    assert NAMES == ("hub_x", "hub_y", "travel", "spot_x", "spot_y", "wash_x", "wash_y")
    assert SOURCE.isascii() and len(SOURCE) <= 1024
    assert all(line and line == line.strip() for line in SOURCE.split("\n"))
    function = ast.parse(inspect.getsource(direct)).body[0]
    unpack, loop, result = function.body
    assert tuple(node.id for node in unpack.targets[0].elts) == NAMES
    assert tuple(node.id for node in result.value.elts) == NAMES
    assert isinstance(loop, ast.For) and not loop.orelse
    assert ast.dump(loop.iter) == ast.dump(ast.parse("range(ticks)").body[0].value)
    body = ast.Module(body=loop.body, type_ignores=[])
    assert ast.dump(body) == ast.dump(ast.parse(SOURCE))


def position(state, ticks):
    x, y, speed, *lamps = state
    cosine, sine = ((1, 0), (0, 1), (-1, 0), (0, -1))[ticks % 4]
    end = x + ticks * speed
    answer = [end, y, speed]
    for px, py in zip(lamps[::2], lamps[1::2]):
        dx, dy = px - x, py - y
        answer.extend((end + cosine * dx - sine * dy, y + sine * dx + cosine * dy))
    return tuple(answer)


def main():
    check_body()
    states = []
    for seed in range(-9, 23):
        state = generate(seed)
        assert state == generate(seed)
        assert type(state) is tuple and len(state) == len(NAMES)
        assert all(type(v) is int and abs(v) <= 1_000_000 for v in state)
        states.append(state)
    states.extend([(0,) * 7, (10**6, -10**6, 10**6, -10**6, 0, 0, 10**6),
                   (0, 10, -25, 0, 10, 5, -3), (7, 13, 0, 18, -1, -5, 19)])
    basis = [tuple(int(i == j) for i in range(7)) for j in range(7)]
    states.extend(basis)
    checked = 0
    for state in states:
        for ticks in (0, 1, 2, 3, 4, 5, 7, 8, 11, 16, 33, 64):
            actual = direct(state, ticks)
            assert type(actual) is tuple and all(type(v) is int for v in actual)
            assert actual == position(state, ticks), (state, ticks)
            checked += 1
        for ticks in range(10**15 - 3, 10**15 + 1):
            finish = position(state, ticks)
            assert position(position(state, ticks - 7), 7) == finish
            assert max(abs(v).bit_length() for v in finish) <= 70
    for vector in basis:
        for ticks in range(10**15 - 3, 10**15 + 1):
            assert max(map(abs, position(vector, ticks))) <= ticks
    print(checked, "small cases verified, plus syntax and large-horizon bounds")


if __name__ == "__main__":
    main()
