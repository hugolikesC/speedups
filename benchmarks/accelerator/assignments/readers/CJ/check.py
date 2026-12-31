"""Independent affine oracles from a zero input and unit input columns."""

import ast
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reader import parse


def verify(source, names, expected):
    assert 1 <= len(names) <= 10 and len(set(names)) == len(names)
    assert source.isascii() and len(source) <= 1024
    statements = ast.parse(source).body
    assert 1 <= len(statements) <= 12

    def shape(x):
        if isinstance(x, ast.Name):
            assert x.id in names
            return 1, 1, True
        if isinstance(x, ast.Constant):
            assert type(x.value) is int and 0 <= x.value <= 1000000
            return 1, 1, False
        if isinstance(x, ast.UnaryOp):
            assert isinstance(x.op, ast.USub) and isinstance(x.operand, ast.Constant)
            shape(x.operand)
            return 2, 2, False
        assert isinstance(x, ast.BinOp) and isinstance(x.op, (ast.Add, ast.Sub, ast.Mult))
        n1, d1, v1 = shape(x.left)
        n2, d2, v2 = shape(x.right)
        assert not (isinstance(x.op, ast.Mult) and v1 and v2)
        return n1 + n2 + 1, max(d1, d2) + 1, v1 or v2

    nodes = 0
    for statement in statements:
        assert isinstance(statement, (ast.Assign, ast.AugAssign))
        rhs = statement.value
        for x in rhs.elts if isinstance(rhs, ast.Tuple) else (rhs,):
            count, depth, variable = shape(x)
            assert count <= 48 and depth <= 16
            nodes += count
            if isinstance(statement, ast.AugAssign) and isinstance(statement.op, ast.Mult):
                assert not variable
    assert nodes <= 200
    got = parse(source, names)
    assert type(got) is tuple and len(got) == len(names)
    for row in got:
        assert type(row) is tuple and len(row) == len(names) + 1
        assert all(type(x) is int and abs(x) <= 1000000 for x in row)
    assert got == expected, (source, names, got, expected)


def expression(rng, names, points):
    # Pair a syntax example with arithmetic on its input samples.
    x, y, z = (rng.choice(names) for _ in range(3))
    xs, ys, zs = points[x], points[y], points[z]
    a, b = rng.randint(-3, 3), rng.randint(-3, 3)
    kind = rng.randrange(9)
    if kind == 0:
        return x, xs
    if kind == 1:
        return str(a), (a,) * len(xs)
    if kind == 2:
        return f"{x}+{y}*{a}-{z}", tuple(u + a*v - w for u, v, w in zip(xs, ys, zs))
    if kind == 3:
        return f"({a} - {x}) * ({b} + 2)", tuple((a-u)*(b+2) for u in xs)
    if kind == 4:
        return (f"-3*({x}-{y})+{a}*({z}+{b})",
                tuple(3*(v-u) + a*w + a*b for u, v, w in zip(xs, ys, zs)))
    if kind == 5:
        return f"{x}-({x}-{y})-{b}", tuple(v-b for v in ys)
    if kind == 6:
        return f"({x}+{a}*{y})*({b} - -1)", tuple((u+a*v)*(b+1) for u, v in zip(xs, ys))
    if kind == 7:
        return f"{x} * -2 * (1 - 3) + -5", tuple(4*u-5 for u in xs)
    return f"(({a}*{b}) - 2) * ({x} + 1)", tuple((a*b-2)*(u+1) for u in xs)


def random_block(rng):
    pool = ("x", "x2", "x_2", "Line9", "rate", "X", "first_a", "w7", "z", "sum2")
    names = tuple(rng.sample(pool, rng.randint(1, 10)))
    # Each variable tracks the result at zero and at every basis input.
    points = {name: (0,) + tuple(int(name == other) for other in names) for name in names}
    lines = []
    for _ in range(rng.randint(1, 4)):
        op = rng.choice(("=", "+=", "-=", "*=", "parallel", "rotate"))
        if len(names) > 1 and op in ("parallel", "rotate"):
            targets = rng.sample(names, rng.randint(2, min(3, len(names))))
            if op == "rotate":
                values = targets[1:] + targets[:1]
                results = [points[key] for key in values]
            else:
                values, results = zip(*(expression(rng, names, points) for _ in targets))
            lines.append(", ".join(targets) + " = " + ", ".join(values))
            points.update(zip(targets, results))
        else:
            name = rng.choice(names)
            before = points[name]
            if op == "*=":
                a, b = rng.randint(-3, 3), rng.randint(-3, 3)
                text = f"({a}-{b}) * -1"
                result = tuple((b-a)*v for v in before)
            else:
                text, vector = expression(rng, names, points)
                if op == "+=":
                    result = tuple(a+b for a, b in zip(before, vector))
                elif op == "-=":
                    result = tuple(a-b for a, b in zip(before, vector))
                else:
                    op, result = "=", vector
            lines.append(name + " " + op + " " + text)
            points[name] = result
        matrix = tuple(tuple(v-row[0] for v in row[1:]) + (row[0],) for row in points.values())
        assert all(abs(value) <= 1000000 for row in matrix for value in row)
    return "\n".join(lines), names, matrix


def check():
    verify("x += 2\ny += x", ("x", "y"), ((1, 0, 2), (1, 1, 2)))
    verify("x, y = x+2, y+x", ("x", "y"), ((1, 0, 2), (1, 1, 0)))
    verify("x,y=y,x\nx *= -2\ny -= x", ("x", "y"), ((0, -2, 0), (1, 2, 0)))
    verify("z = 0\nz += z\nz = -1000000", ("z",), ((0, -1000000),))
    verify("u=65536*65536*(v-1)-(v-1)*65536*65536+v-1",
           ("u", "v"), ((0, 1, -1), (0, 1, 0)))
    # Four sequential updates exchange the inputs. Three exchanges reach
    # the twelve-line limit and leave the original inputs reversed.
    verify("a+=b\nb-=a\na+=b\nb*=-1\na+=b\nb-=a\na+=b\nb*=-1\na+=b\nb-=a\na+=b\nb*=-1",
           ("a", "b"), ((0, 1, 0), (1, 0, 0)))
    verify("u=u+u+u+u+u+u+u+u+u+u+u+u+u+u+u+u", ("u",), ((16, 0),))
    verify("value=(2 + (3 - -5)) * (value - 7) * -2\nvalue *= (2 - 5)",
           ("value",), ((60, -420),))
    long_name = "origin" + "A" * 504
    verify(f"{long_name} += {long_name}", (long_name,), ((2, 0),))
    names = tuple("abcdefghij")
    verify("a,b,c,d,e,f,g,h,i,j=j,i,h,g,f,e,d,c,b,a", names,
           tuple(tuple(int(i+j == 9) for j in range(10)) + (0,) for i in range(10)))
    row = (1000000, -1000000) * 5 + (-1000000,)
    verify("a=1000000*(a-b+c-d+e-f+g-h+i-j)-1000000", names,
           (row,) + tuple(tuple(int(i == j) for j in range(10)) + (0,) for i in range(1, 10)))
    rng = Random(51229)
    distinct = set()
    for _ in range(600):
        source, names, expected = random_block(rng)
        if (source, names) not in distinct:
            distinct.add((source, names))
            verify(source, names, expected)
            if len(distinct) == 512:
                break
    assert len(distinct) == 512


if __name__ == "__main__":
    check()
