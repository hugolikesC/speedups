"""Compare packed affine rows with explicit vectors built from syntax trees."""

import ast
import builtins
import keyword
from pathlib import Path
from random import Random
import sys


sys.path.insert(0, str(Path(__file__).resolve().parent))
from reader import parse


def reference(source, names):
    assert 1 <= len(names) == len(set(names)) <= 10
    for name in names:
        assert name[0].isalpha() and name.isidentifier() and name.isascii()
        assert not keyword.iskeyword(name) and not keyword.issoftkeyword(name)
        assert name not in vars(builtins)
    assert len(source) <= 1024 and source.isascii()
    assert all(c.isalnum() or c in "_ (),+-*=\n" for c in source)
    statements = ast.parse(source).body
    assert 1 <= len(statements) == len(source.split("\n")) <= 12
    dim = len(names)
    vectors = [tuple(int(i == j) for j in range(dim + 1)) for i in range(dim)]
    nodes = 0

    def combine(op, a, b):
        if isinstance(op, ast.Add):
            return tuple(x + y for x, y in zip(a, b))
        if isinstance(op, ast.Sub):
            return tuple(x - y for x, y in zip(a, b))
        assert isinstance(op, ast.Mult)
        if any(a[:-1]):
            assert not any(b[:-1])
            return tuple(x * b[-1] for x in a)
        return tuple(a[-1] * y for y in b)

    def expand(node, depth):
        nonlocal nodes
        nodes += 1
        assert depth <= 16
        if isinstance(node, ast.Name):
            return vectors[names.index(node.id)], True
        if isinstance(node, ast.Constant):
            assert type(node.value) is int and 0 <= node.value <= 1000000
            return (0,) * dim + (node.value,), False
        if isinstance(node, ast.UnaryOp):
            assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
            vector, _ = expand(node.operand, depth + 1)
            return tuple(-x for x in vector), False
        assert isinstance(node, ast.BinOp)
        a, avar = expand(node.left, depth + 1)
        b, bvar = expand(node.right, depth + 1)
        if isinstance(node.op, ast.Mult):
            assert not (avar and bvar)
        return combine(node.op, a, b), avar or bvar

    for stmt in statements:
        if isinstance(stmt, ast.AugAssign):
            labels, inputs = [stmt.target], [stmt.value]
        else:
            assert isinstance(stmt, ast.Assign) and len(stmt.targets) == 1
            target = stmt.targets[0]
            if isinstance(target, ast.Tuple):
                labels, inputs = target.elts, stmt.value.elts
            else:
                labels, inputs = [target], [stmt.value]
        indices = [names.index(item.id) for item in labels]
        assert len(indices) == len(inputs) == len(set(indices))
        updates = []
        for i, item in zip(indices, inputs):
            old = nodes
            row, has_variable = expand(item, 1)
            assert nodes - old <= 48
            if isinstance(stmt, ast.AugAssign):
                assert not (isinstance(stmt.op, ast.Mult) and has_variable)
                row = combine(stmt.op, vectors[i], row)
            assert all(abs(x) <= 1000000 for x in row)
            updates.append((i, row))
        for i, row in updates:
            vectors[i] = row
    assert nodes <= 200
    return tuple(vectors)


def check(source, names, hand=None):
    expected = reference(source, names)
    if hand is not None:
        assert hand == expected
    actual = parse(source, names)
    assert type(actual) is tuple and len(actual) == len(names)
    for row in actual:
        assert type(row) is tuple and len(row) == len(names) + 1
        assert all(type(x) is int for x in row)
    assert actual == expected, (source, names, actual, expected)


def edge_cases():
    names = ("x", "y")
    check("x += 2\ny += x", names, ((1, 0, 2), (1, 1, 2)))
    check("x,y=x+2,y+x", names, ((1, 0, 2), (1, 1, 0)))
    check("x,y=y,x", names, ((0, 1, 0), (1, 0, 0)))
    check("x = -3 * (y - -2) + (4-6)*(x - 1)", names, ((-2, -3, -4), (0, 1, 0)))
    check("x *=-2\ny-=x\nx,y = y, x-y", names)
    check("x, y = (x--3), (y*-2)\ny *= (-2-3)*(-1+4)", names)
    check("x = 0\nx -= -0\ny += x\nx = y\nx -= x", names)
    check("x=-1000000*x+1000000*y-1000000", names)
    check("x*=1000000*1000000 - 999999*1000000\ny-=-1000000", names)
    check("x = (y)\ny = (0)\nx *= -1000000", names)
    check("v *= (2-2)*1000000\nv = v-1000000", ("v",), ((0, -1000000),))
    check("x=65536*65536*256*y - 65536*(y*256)*65536 + x-1", names)
    check("x=(1000000*1000000*1000000)*(x-y)-(x-y)*1000000*1000000*1000000-1", names)
    check("x=" + "(" * 128 + "x-(y--1)" + ")" * 128, names)
    check("x=" + " " * 1021 + "y", names, ((0, 1, 0), (0, 1, 0)))
    check("x=- 7 * (x - (y + - 1)) - (- 2) * (y - (x + 4))", names,
          ((-9, 9, -15), (0, 1, 0)))
    check("\n".join(["x,y = y, x + 1"] * 12), names)
    many = ("b2", "z", "b", "a", "q7", "r", "carry_4", "B", "qty", "last")
    check(",".join(many) + "=" + ",".join(many[::-1]), many)
    # Every neighbour has the opposite sign. The negative constants and
    # extreme coefficients exercise all eleven physical fields.
    alternating = "+".join(
        ("-1000000" if i % 2 else "1000000") + "*" + name
        for i, name in enumerate(many)
    )
    check("a=" + alternating + "-1000000", many)


def variations():
    rng = Random(5151)
    pool = ("balance", "units", "new_2", "fee", "x", "X", "x1", "offset", "bin7", "delta")

    def expression(names):
        a, b = rng.choice(names), rng.choice(names)
        literal = str(rng.randrange(-5, 6))
        return rng.choice((
            a, literal, f"{a}+{b}", f"{a}-{b}*2", f"({a} - {b}) * (-2)",
            f"{a}--3", f"{literal} + {b}", f"(-2+3)*({a}+{b})",
            f"({b}-{a})+({a}-{b})", f"{a}*-2 - {literal}", f"3*({a}-1)+{b}",
            f"({a}+{literal})*(1-3)", f"{b} - (1-3)*{a}", f"0*({a}+{b})",
        ))

    for trial in range(512):
        names = tuple(rng.sample(pool, 1 + trial % 10))
        lines = []
        for _ in range(1 + rng.randrange(5)):
            mode = rng.randrange(6)
            if len(names) > 1 and mode >= 4:
                cols = rng.sample(names, rng.randint(2, min(3, len(names))))
                vals = [expression(names) for _ in cols]
                lines.append(", ".join(cols) + " = " + ", ".join(vals))
            else:
                op = ("=", "+=", "-=", "*=")[mode % 4]
                value = rng.choice(("-2", "0", "1", "(3 - 2)*-3")) if op == "*=" else expression(names)
                lines.append(rng.choice(names) + " " + op + " " + value)
        source = "\n".join(lines)
        check(source, names)
        check(source.replace(" ", ""), names)


if __name__ == "__main__":
    edge_cases()
    variations()
    print("Verified explicit edge cases and 512 generated blocks in two spacing styles")
