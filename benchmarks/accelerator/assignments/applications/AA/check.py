"""Check the literal step and recover stock lengths from the endpoints."""

import ast
import inspect
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import NAMES, SOURCE, direct, generate


def check_body():
    assert type(NAMES) is tuple and 3 <= len(NAMES) <= 8
    assert len(set(NAMES)) == len(NAMES)
    assert SOURCE.isascii() and len(SOURCE) <= 1024
    assert 1 <= len(SOURCE.splitlines()) <= 12
    function, = ast.parse(inspect.getsource(direct)).body
    unpack, loop, reply = function.body
    assert tuple(v.id for v in unpack.targets[0].elts) == NAMES
    assert tuple(v.id for v in reply.value.elts) == NAMES
    assert isinstance(loop, ast.For) and not loop.orelse
    assert loop.iter.func.id == "range" and len(loop.iter.args) == 1
    assert loop.iter.args[0].id == "ticks"
    literal = ast.Module(body=loop.body, type_ignores=[])
    assert ast.dump(literal) == ast.dump(ast.parse(SOURCE))


def by_endpoints(state, count):
    x, y, depth, rise, posts, trim = state
    end_x = x + depth * count
    end_y = y + rise * count
    # Pair the first and last post heights. Two posts per tread
    # cancel the denominator of the arithmetic mean.
    posts += count * (y + rise + end_y)
    trim += 2 * ((end_x - x) + (end_y - y))
    return end_x, end_y, depth, rise, posts, trim


def main():
    check_body()
    # A 10 mm plinth gives post lengths 30 and 50 on two steps.
    assert direct((-40, 10, 80, 20, 0, 0), 2) == (120, 50, 80, 20, 160, 400)
    for seed in range(-50, 190):
        state = generate(seed)
        assert type(state) is tuple and state == generate(seed)
        assert len(state) == len(NAMES)
        assert all(type(v) is int and abs(v) <= 1000000 for v in state)
        ticks = (seed + 50) % 61
        answer = direct(state, ticks)
        assert type(answer) is tuple and all(type(v) is int for v in answer)
        assert answer == by_endpoints(state, ticks)
        assert direct(state, 0) == state
        a = ticks // 2
        assert direct(direct(state, a), ticks - a) == answer

    # Check growth by the formula only. Include the columns of the
    # composed linear map by starting from each unit input in turn.
    horizon = 10**15
    for i in range(len(NAMES)):
        basis = tuple(int(j == i) for j in range(len(NAMES)))
        column = by_endpoints(basis, horizon)
        assert max(abs(v).bit_length() for v in column) <= 100
    largest = by_endpoints((200, 60, 140, 37, 0, 0), horizon)
    assert max(abs(v).bit_length() for v in largest) <= 106
    print("Checked the loop body, 240 layouts, a hand example and growth bounds.")


if __name__ == "__main__":
    main()
