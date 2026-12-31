"""Compare the literal update with cubic samples and exact matrix powers."""

import ast
import sys
from math import comb
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import workload


def check_source():
    tree = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    function = next(s for s in tree.body if isinstance(s, ast.FunctionDef) and s.name == "direct")
    unpack, loop, result = function.body
    assert tuple(item.id for item in unpack.targets[0].elts) == workload.NAMES
    assert tuple(item.id for item in result.value.elts) == workload.NAMES
    assert isinstance(loop, ast.For) and not loop.orelse
    assert loop.iter.func.id == "range" and loop.iter.args[0].id == "ticks"
    assert workload.SOURCE.isascii() and len(workload.SOURCE) <= 1024
    body = ast.Module(body=loop.body, type_ignores=[])
    assert ast.dump(body) == ast.dump(ast.parse(workload.SOURCE))


def geometry(axis):
    origin, delta, accel, jerk = axis
    scale = -jerk // 12
    assert scale and jerk == -12 * scale
    duration = (delta // scale + 2) // 3
    assert duration in range(16, 49, 4)
    assert delta == scale * (3*duration - 2)
    assert accel == scale * (6*duration - 12)
    return origin, scale, duration


def sample(curve, tick):
    # Sample the underlying smoothstep at four consecutive frame times.
    origin, scale, duration = curve
    a, b, c, d = (origin + scale * t*t * (3*duration - 2*t)
                  for t in range(tick, tick+4))
    return a, b-a, c-2*b+a, d-3*c+3*b-a


def power(t):
    # The one-step matrix has ones on the diagonal and superdiagonal.
    # Shifting four places gives zero, so the binomial expansion ends here.
    p, q = comb(t, 2), comb(t, 3)
    return ((1, t, p, q), (0, 1, t, p), (0, 0, 1, t), (0, 0, 0, 1))


def apply(rows, axis):
    return tuple(sum(x*y for x, y in zip(row, axis)) for row in rows)


def main():
    check_source()
    trials = 0
    huge = 10**15
    large = power(huge)
    assert max(v.bit_length() for row in large for v in row) <= 150
    for seed in range(-24, 168):
        state = workload.generate(seed)
        assert type(state) is tuple and len(state) == len(workload.NAMES) == 8
        assert state == workload.generate(seed)
        assert all(type(x) is int and abs(x) <= 1000000 for x in state)
        cx, cy = geometry(state[:4]), geometry(state[4:])
        length = cx[2]
        assert length == cy[2]
        assert 64*1024 <= abs(cx[1]) * length**3 <= 512*1024
        assert 8*1024 <= abs(cy[1]) * length**3 <= 256*1024
        for tick in (0, 1, 2, length//2, length-1, length, length+3):
            expected = sample(cx, tick) + sample(cy, tick)
            result = workload.direct(state, tick)
            assert type(result) is tuple and all(type(x) is int for x in result)
            assert result == expected, (seed, tick, result, expected)
            trials += 1
        # The extrapolation check never invokes a long literal loop.
        future = apply(large, state[:4]) + apply(large, state[4:])
        assert future == sample(cx, huge) + sample(cy, huge)
        assert max(abs(v).bit_length() for v in future) <= 172

    # A 16-frame shot moves four pixels right and eight up in screen coordinates.
    point = (0, 46, 84, -12, 0, -92, -168, 24)
    assert workload.direct(point, 8)[::4] == (2048, -4096)
    assert workload.direct(point, 16)[::4] == (4096, -8192)
    print(f"OK, {trials} literal comparisons and 192 large extrapolations")


if __name__ == "__main__":
    main()
