"""Compare the token reader to ordinary coefficient vectors from syntax trees."""

import ast
import builtins
import keyword
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from reader import parse


def combine(left, right, op):
    a, left_named = left
    b, right_named = right
    if isinstance(op, ast.Add):
        result = tuple(x + y for x, y in zip(a, b))
    elif isinstance(op, ast.Sub):
        result = tuple(x - y for x, y in zip(a, b))
    else:
        assert isinstance(op, ast.Mult) and not (left_named and right_named)
        scale, vector = (b[-1], a) if left_named else (a[-1], b)
        result = tuple(scale * x for x in vector)
    return result, left_named or right_named


def coefficients(node, rows):
    if isinstance(node, ast.Name):
        return rows[node.id], True
    if isinstance(node, ast.BinOp):
        return combine(coefficients(node.left, rows), coefficients(node.right, rows), node.op)
    sign = 1
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub)
        sign = -1
        node = node.operand
    assert isinstance(node, ast.Constant) and type(node.value) is int
    assert 0 <= node.value <= 1000000
    return (0,) * len(rows) + (sign * node.value,), False


def size(node):
    if isinstance(node, ast.BinOp):
        x, a = size(node.left)
        y, b = size(node.right)
        return 1 + x + y, 1 + max(a, b)
    if isinstance(node, ast.UnaryOp):
        return 2, 2
    return 1, 1


def unpacked(source, names):
    # Only inspect syntax. Algebra on separate vectors supplies the oracle.
    assert 1 <= len(names) <= 10 and len(set(names)) == len(names)
    for name in names:
        assert name.isascii() and name.isidentifier() and name[0].isalpha()
        assert not keyword.iskeyword(name) and not keyword.issoftkeyword(name)
        assert not hasattr(builtins, name)
    assert source.isascii() and len(source) <= 1024
    assert all(c.isalnum() or c in "_ (),+-*=\n" for c in source)
    lines = source.split("\n")
    assert 1 <= len(lines) <= 12 and all(line and line == line.lstrip() for line in lines)
    rows = {name: tuple(int(x == name) for x in names) + (0,) for name in names}
    statements = ast.parse(source).body
    assert len(statements) == len(lines)
    nodes = 0
    for statement in statements:
        if isinstance(statement, ast.AugAssign):
            lhs = [statement.target]
            rhs = [statement.value]
        else:
            assert isinstance(statement, ast.Assign) and len(statement.targets) == 1
            target = statement.targets[0]
            if isinstance(target, ast.Tuple):
                assert isinstance(statement.value, ast.Tuple)
                lhs = target.elts
                rhs = statement.value.elts
                assert 2 <= len(lhs) <= 10
            else:
                lhs = [target]
                rhs = [statement.value]
        assert len({x.id for x in lhs}) == len(lhs) == len(rhs)
        next_rows = {}
        for target, value in zip(lhs, rhs):
            assert target.id in rows
            count, depth = size(value)
            assert count <= 48 and depth <= 16
            nodes += count
            vector = coefficients(value, rows)
            if isinstance(statement, ast.AugAssign):
                vector = combine((rows[target.id], True), vector, statement.op)
            assert all(abs(c) <= 1000000 for c in vector[0])
            next_rows[target.id] = vector[0]
        rows.update(next_rows)
    assert nodes <= 200
    return tuple(rows[name] for name in names)


def verify(source, names):
    want = unpacked(source, names)
    got = parse(source, names)
    assert type(got) is tuple and len(got) == len(names)
    for row in got:
        assert type(row) is tuple and len(row) == len(names) + 1
        assert all(type(c) is int for c in row)
    assert got == want, (source, names, got, want)


def hand_cases():
    xy = ("x", "y")
    assert parse("x += 2\ny += x", xy) == ((1, 0, 2), (1, 1, 2))
    assert parse("x, y = x+2, y+x", xy) == ((1, 0, 2), (1, 1, 0))
    verify("x=-1000000*x-1000000", ("x",))
    verify("x,y=y,x\nx -= y*-3 + 2\ny *= (4 - 3 * 2)", xy)
    verify("x=0\ny=x+y\nx,y=y-2,x+1\nx *= 0\nx += y", xy)
    verify("x=-0\nx *= -9\nx -= -1\ny = x - -2 * (3 - 7)", xy)
    verify("x=x--2*-3-(y-(x--8))\ny*=-1*-2", xy)
    verify("x += 2 * (3 - (5 - 7)) * (x + y) * -2\nx -= x", xy)
    verify("z9,xx,x = xx, x + z9, z9 - xx\nxx -= x", ("x", "xx", "z9"))
    verify("x,y=y*1000000-1,-1000000*x+1000000", xy)
    # An intermediate can collide exactly with the next packed place.
    verify("x=(65536*65536*y-x)+x-y*65536*65536+y-1", xy)
    verify("x=65536*65536-y-(65536*65536-1)", xy)
    # These temporary values exceed the entire packed row by several places.
    verify(
        "x=1000000*1000000*1000000*1000000*1000000*1000000*1000000*1000000*1000000*(y-1)"
        "-(y-1)*1000000*1000000*1000000*1000000*1000000*1000000*1000000*1000000*1000000+x-1",
        xy,
    )
    verify("x=" + "(" * 12 + "y*-1" + ")" * 12, xy)
    verify(
        "x+=1\ny-=x\nx,y=y,x\nx=0\ny=9\nx*=2\ny*=-1\n"
        "x-=y\ny+=x\nx=y\ny=x+2\nx,y=y,x",
        xy,
    )
    verify("aA,aB,aC,aD,aE,aF,aG,aH,aI,aJ=aB,aC,aD,aE,aF,aG,aH,aI,aJ,aA",
           ("aE", "aB", "aJ", "aH", "aF", "aG", "aI", "aA", "aD", "aC"))


def expression(rng, names):
    x, y = rng.choice(names), rng.choice(names)
    a, b = rng.randint(-2, 2), rng.randint(-2, 2)
    c = rng.randint(-9, 9)
    return rng.choice((
        f"{x} - {y} * {a} + {c}",
        f"({x} - {y}) * ({a} - 1)",
        f"{c} + {y} - ({a} * ({x} + {y}))",
        f"{x} * {a} * {b} - {y} + {c}",
        f"({x} - {y}) - ({x} - {y}) + {c}",
        f"(-2 * ({x} - {c}) + ({y} + {c}))",
        f"({a} + {b}) * {x} + {y}",
        f"{x} - ({y} - {c}) * ({a} * {b})",
        f"{c}",
        x,
    ))


def example(rng):
    pool = ("hours", "x", "x1", "x_1", "Rate", "a2B", "count", "base", "z", "C")
    names = tuple(rng.sample(pool, rng.randint(1, 10)))
    lines = []
    for _ in range(rng.randint(1, 4)):
        mode = rng.randrange(6)
        target = rng.choice(names)
        if mode == 3:
            line = f"{target} *= ({rng.randint(-2, 2)} - {rng.randint(-2, 2)}) * -1"
        elif mode >= 4 and len(names) >= 2:
            targets = rng.sample(names, rng.randint(2, min(3, len(names))))
            values = targets[1:] + targets[:1] if mode == 4 else [
                expression(rng, names) for _ in targets
            ]
            line = ", ".join(targets) + " = " + ", ".join(values)
        else:
            op = rng.choice(("=", "+=", "-="))
            line = f"{target} {op} {expression(rng, names)}"
        if rng.getrandbits(1):
            line = line.replace(" ", "")
        lines.append(line)
    return "\n".join(lines), names


if __name__ == "__main__":
    hand_cases()
    generator = Random(825613)
    tested = set()
    for _ in range(640):
        source, names = example(generator)
        verify(source, names)
        tested.add((source, names))
    assert len(tested) >= 300
    print(f"Verified {len(tested)} distinct generated blocks plus the hand cases")
