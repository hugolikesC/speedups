"""Check the fixed frame instructions and total displacement."""

import ast
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import NAMES, SOURCE, direct, generate


def check_body():
    assert NAMES == ("cloud_x", "ridge_x", "fence_x", "pan", "ramp", "wind")
    assert SOURCE.isascii() and len(SOURCE) <= 1024
    tree = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    function, = (n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "direct")
    unpack, loop, result = function.body
    assert tuple(t.id for t in unpack.targets[0].elts) == NAMES
    assert tuple(t.id for t in result.value.elts) == NAMES
    assert isinstance(loop, ast.For) and not loop.orelse
    assert ast.dump(loop.iter) == ast.dump(ast.parse("range(ticks)").body[0].value)
    body = ast.Module(body=loop.body, type_ignores=[])
    assert ast.dump(body) == ast.dump(ast.parse(SOURCE))


def projection(state, frames):
    cloud, ridge, fence, initial, acceleration, wind = state
    first = initial + acceleration
    last = initial + frames * acceleration
    # Multiply the average speed by the frame count, then convert
    # sixteenths of a pixel to sixty-fourths.
    travel = 2 * frames * (first + last)
    assert travel % 4 == 0
    return (cloud + frames * wind - travel // 4, ridge - travel // 2,
            fence - travel, last, acceleration, wind)


def check():
    check_body()
    horizon = 10**15
    examples = 0
    for seed in range(-64, 64):
        state = generate(seed)
        assert type(state) is tuple and len(state) == len(NAMES)
        assert state == generate(seed)
        assert all(type(v) is int and abs(v) <= 10**6 for v in state)
        for frames in (0, 1, 2, 3, 12, 23, 48, 97, 144):
            actual = direct(state, frames)
            assert type(actual) is tuple and all(type(v) is int for v in actual)
            assert actual == projection(state, frames), (seed, frames)
            examples += 1
        assert max(map(abs, projection(state, horizon))) < 2**101

    # A reversal returns the fence and ridge to their starting positions.
    assert direct((1, 2, 3, -3, 1, 7), 5) == (36, 2, 3, 2, 1, 7)
    # Check the long projection on the basis without looping over frames.
    d = len(NAMES)
    for i in range(d):
        basis = tuple(int(i == j) for j in range(d))
        whole = projection(basis, horizon)
        assert max(map(abs, whole)) < 2**101
        assert projection(projection(basis, horizon - 37), 37) == whole
    print("Passed syntax, reversal, projection and", examples, "small frame checks")


if __name__ == "__main__":
    check()
