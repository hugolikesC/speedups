"""Compare the reader with independently computed scalar examples."""

import ast
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reader import parse


def check(source, names, expected):
    assert source.isascii() and 1 <= len(source) <= 1024
    tree = ast.parse(source)
    assert 1 <= len(tree.body) <= 12 and len(list(ast.walk(tree))) <= 200
    for node in ast.walk(tree):
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Mult):
            assert any(not any(isinstance(n, ast.Name) for n in ast.walk(side))
                       for side in (node.left, node.right))
        if isinstance(node, ast.AugAssign) and isinstance(node.op, ast.Mult):
            assert not any(isinstance(n, ast.Name) for n in ast.walk(node.value))
    got = parse(source, names)
    assert type(got) is tuple and all(type(row) is tuple for row in got)
    assert all(type(x) is int for row in got for x in row)
    assert got == expected, (names, source, got, expected)
    return got


def hand_cases():
    xy = ("x", "y")
    check("x += 2\ny += x", xy, ((1, 0, 2), (1, 1, 2)))
    check("x, y = x+2, y+x", xy, ((1, 0, 2), (1, 1, 0)))
    check("x,y,z=y,z,x\nx, z=z+2,x-1\nz -= y", ("x", "y", "z"),
          ((1, 0, 0, 2), (0, 0, 1, 0), (0, 1, -1, -1)))
    check("x=-1000000*y-1000000\ny=1000000+x", xy,
          ((0, -1000000, -1000000), (0, -1000000, 0)))
    check("y = 0\nx = y - - 3\ny *= -7", xy, ((0, 0, 3), (0, 0, 0)))
    check("x   *=   (-2--3) * (1-4)\nx -= -4 * -2", ("x",), ((-3, -8),))
    check("x = 1000000*1000000*1000000*x - x*1000000*1000000*1000000 + y",
          xy, ((0, 1, 0), (0, 1, 0)))
    check("x = 7 - 3 * (x - 2 * (5 - y)) + (y - x) * -4", xy,
          ((1, -10, 37), (0, 1, 0)))
    check("\n".join(["x += 1"] * 12), ("x",), ((1, 12),))
    long_name = "n" + "0" * 510
    check(long_name + "= " + long_name, (long_name,), ((1, 0),))
    ten = tuple("r" + str(i) for i in range(10))
    check(", ".join(ten) + " = " + ",".join(reversed(ten)), ten,
          tuple(tuple(int(i + j == 9) for j in range(10)) + (0,) for i in range(10)))
    check("r0 = -1-r0-r1-r2-r3-r4-r5-r6-r7-r8-r9", ten,
          ((-1,) * 11,) + tuple(tuple(int(i == j) for j in range(10)) + (0,)
                                for i in range(1, 10)))


def matrix(points, names):
    # A function value at zero gives the offset. Unit probes isolate each slope.
    zero = points[0]
    return tuple(tuple(p[x] - zero[x] for p in points[1:-1]) + (zero[x],)
                 for x in names)


def example(rng, names):
    d = len(names)
    probe = tuple(rng.randint(-1000, 1000) for _ in names)
    points = [{x: int(i == j) for i, x in enumerate(names)} for j in range(-1, d)]
    points.append(dict(zip(names, probe)))
    lines = []
    for _ in range(5):
        x, a, b, c = rng.choices(names, k=4)
        k, m = rng.randint(-3, 3), rng.randint(-3, 3)
        kind = rng.randrange(9)
        if kind == 0 and d >= 2:
            x, y = rng.sample(names, 2)
            line = f"{x}, {y} = {y}, {x}"
            for p in points:
                p[x], p[y] = p[y], p[x]
        elif kind == 1 and d >= 2:
            x, y = rng.sample(names, 2)
            line = f"{x},{y}={k}*{y}+{b},{x}-{a}*{m}"
            for p in points:
                p[x], p[y] = k * p[y] + p[b], p[x] - m * p[a]
        elif kind == 2:
            line = f"{x} *= ({k} - {m})"
            for p in points:
                p[x] *= k - m
        elif kind == 3:
            line = f"{x} += {a} - {k} * ({b} - {c})"
            for p in points:
                p[x] += p[a] + k * (p[c] - p[b])
        elif kind == 4:
            line = f"{x} -= {a} * {k} + {m}"
            for p in points:
                p[x] = p[x] - k * p[a] - m
        elif kind == 5:
            line = f"{x} = ({a} + {b})*{k} - {b}*{k}"
            for p in points:
                p[x] = p[a] * k
        elif kind == 6:
            line = f"{x} = {k} - ({m} - ({a} - {b}))"
            for p in points:
                p[x] = k - m + p[a] - p[b]
        elif kind == 7:
            line = f"{x} = {k}"
            for p in points:
                p[x] = k
        else:
            line = f"{x} = ({k} + {m}) * ({a} - {b}) + {c}"
            for p in points:
                p[x] = (k + m) * p[a] - (k + m) * p[b] + p[c]
        lines.append(line if rng.randrange(2) else line.replace(" ", ""))
        assert all(abs(v) <= 1_000_000 for row in matrix(points, names) for v in row)

    source = "\n".join(lines)
    got = check(source, names, matrix(points, names))
    for name, row in zip(names, got):
        assert row[-1] + sum(a * t for a, t in zip(row, probe)) == points[-1][name]
    return source


if __name__ == "__main__":
    hand_cases()
    rng = Random(517)
    pool = ("a", "a0", "a_0", "A", "line4", "B", "c7", "D0", "e__", "s3")
    blocks = {example(rng, tuple(rng.sample(pool, d))) for d in range(1, 11) for _ in range(48)}
    assert len(blocks) >= 300
    print(f"Passed 12 hand cases and {len(blocks)} distinct generated blocks.")
