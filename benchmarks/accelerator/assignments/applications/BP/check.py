"""Compare the literal step with independently placed frame boundaries."""

import ast
import builtins
import inspect
import keyword
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import NAMES, SOURCE, direct, generate


def check_source():
    assert type(NAMES) is tuple and len(set(NAMES)) == len(NAMES) == 5
    for name in NAMES:
        assert name.isascii() and name[0].isalpha() and name.isidentifier()
        assert not keyword.iskeyword(name) and not keyword.issoftkeyword(name)
        assert name not in vars(builtins)
    assert SOURCE.isascii() and 1 <= len(SOURCE) <= 1024
    assert all(c.isalnum() or c in "_ (),+-*=\n" for c in SOURCE)
    lines = SOURCE.split("\n")
    assert 1 <= len(lines) <= 12 and all(line and line == line.strip() for line in lines)
    source = ast.parse(SOURCE)
    assert {node.id for node in ast.walk(source) if isinstance(node, ast.Name)} == set(NAMES)
    function = ast.parse(inspect.getsource(direct)).body[0]
    unpack, loop, result = function.body
    assert tuple(v.id for v in unpack.targets[0].elts) == NAMES
    assert tuple(v.id for v in result.value.elts) == NAMES
    assert isinstance(loop, ast.For) and not loop.orelse
    assert ast.dump(loop.iter) == ast.dump(ast.parse("range(ticks)").body[0].value)
    assert ast.dump(ast.Module(body=loop.body, type_ignores=[])) == ast.dump(source)


def projected(state, ticks):
    # Boundaries are 5/2 refreshes apart before rounding. Round half
    # refreshes up when the current frame holds for three, down for two.
    start, end, cue, ideal, _ = state
    rounding = end - start - 2
    first = start + (5 * ticks + rounding) // 2
    last = start + (5 * (ticks + 1) + rounding) // 2
    actual = cue + (last - end) * 48000 // 60
    target = ideal + ticks * 48000 // 24
    return first, last, actual, target, actual - target


def check_growth():
    # Hand-expanded rows with one homogeneous coordinate. Square only the
    # numeric matrix, never run the assignment text or a long literal loop.
    step = (
        (0, 1, 0, 0, 0, 0),
        (1, 0, 0, 0, 0, 5),
        (800, -800, 1, 0, 0, 4000),
        (0, 0, 0, 1, 0, 2000),
        (800, -800, 1, -1, 0, 2000),
        (0, 0, 0, 0, 0, 1),
    )
    for ticks in (10**15 - 1, 10**15):
        power = step
        state = generate(ticks)
        point = (*state, 1)
        remaining = ticks
        while remaining:
            assert max(abs(v).bit_length() for row in power for v in row) <= 61
            if remaining & 1:
                point = tuple(sum(a * b for a, b in zip(row, point)) for row in power)
            remaining >>= 1
            if remaining:
                cols = tuple(zip(*power))
                power = tuple(tuple(sum(a * b for a, b in zip(row, col))
                                    for col in cols) for row in power)
        assert point == (*projected(state, ticks), 1)


def main():
    check_source()
    # The first frame ends 400 samples late. The next ends exactly on time.
    assert direct((0, 3, 2400, 2000, 400), 1) == (3, 5, 4000, 4000, 0)
    assert direct((0, 2, 1600, 2000, -400), 2) == (5, 7, 5600, 6000, -400)
    phases = set()
    count = 0
    for seed in (None, -357, *range(30)):
        state = generate(seed)
        assert state == generate(seed)
        assert type(state) is tuple and len(state) == len(NAMES)
        assert all(type(v) is int and abs(v) <= 1000000 for v in state)
        for ticks in (0, 1, 2, 3, 6, 17, 32, 59, 101):
            answer = direct(state, ticks)
            assert type(answer) is tuple and all(type(v) is int for v in answer)
            assert answer == projected(state, ticks), (seed, ticks)
            phases.add((answer[1] - answer[0], answer[4]))
            count += 1
    assert count == 288
    assert phases == {(2, -400), (2, 0), (3, 0), (3, 400)}
    check_growth()


if __name__ == "__main__":
    main()
