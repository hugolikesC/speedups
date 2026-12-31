"""Check the literal loop and the independent sum over frame numbers."""

import ast
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import NAMES, SOURCE, direct, generate


def check_body():
    tree = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    function, = (f for f in tree.body if isinstance(f, ast.FunctionDef) and f.name == "direct")
    unpack, loop, result = function.body
    assert isinstance(unpack, ast.Assign) and isinstance(result, ast.Return)
    assert tuple(v.id for v in unpack.targets[0].elts) == NAMES
    assert tuple(v.id for v in result.value.elts) == NAMES
    assert isinstance(loop, ast.For) and not loop.orelse
    assert ast.dump(loop.iter) == ast.dump(ast.parse("range(ticks)", mode="eval").body)
    literal = ast.Module(body=loop.body, type_ignores=[])
    assert ast.dump(literal) == ast.dump(ast.parse(SOURCE))
    assert SOURCE.isascii() and len(SOURCE) <= 1024
    assert 1 <= len(loop.body) <= 12


def by_frame_number(state, ticks):
    x, v, a, total, count = state
    frames = 2 * ticks
    # Frame j starts at x + j*v + j*(j-1)*a/2. Group frames 2k and
    # 2k+1 with weights two and three to sum a quadratic in k.
    sum_k = ticks * (ticks - 1) // 2
    sum_k2 = ticks * (ticks - 1) * (2 * ticks - 1) // 6
    total += (5 * x + 3 * v) * ticks + (10 * v + a) * sum_k + 10 * a * sum_k2
    return (
        x + frames * v + frames * (frames - 1) // 2 * a,
        v + frames * a,
        a,
        total,
        count + 5 * ticks,
    )


def main():
    check_body()
    zero = (0,) * len(NAMES)
    basis = [tuple(int(i == j) for i in range(len(NAMES))) for j in range(len(NAMES))]
    states = [zero, *basis, (-7, 11, -3, 17, 10), (5, -1, 2, -13, 5)]
    for seed in range(-12, 12):
        state = generate(seed)
        assert type(state) is tuple and len(state) == len(NAMES)
        assert all(type(v) is int and abs(v) <= 1_000_000 for v in state)
        assert state == generate(seed)
        assert state[3] == state[0] * state[4]
        states.append(state)

    for state in states:
        for ticks in (0, 1, 2, 3, 4, 7, 11, 16, 31, 48, 63):
            result = direct(state, ticks)
            assert type(result) is tuple and all(type(v) is int for v in result)
            assert result == by_frame_number(state, ticks), (state, ticks)

    for ticks, bound in ((1, 1_000_000), (10**15, 2**154 - 1)):
        offset = by_frame_number(zero, ticks)
        assert all(abs(v) <= bound for v in offset)
        for vector in basis:
            image = by_frame_number(vector, ticks)
            assert all(abs(v - c) <= bound for v, c in zip(image, offset))


if __name__ == "__main__":
    main()
