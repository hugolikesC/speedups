"""Verify the returned rows by interpreting arithmetic on scalar states."""

import ast
import operator
import os
from random import Random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reader import parse


OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul}


def inspect_expr(node, names):
    """Return node count, depth and presence of any variable."""
    if isinstance(node, ast.Name):
        assert node.id in names
        return 1, 1, True
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and 0 <= node.value <= 1000000
        return 1, 1, False
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        inspect_expr(node.operand, names)
        return 2, 2, False
    assert isinstance(node, ast.BinOp) and type(node.op) in OPS
    a, d, x = inspect_expr(node.left, names)
    b, h, y = inspect_expr(node.right, names)
    assert not (x and y and isinstance(node.op, ast.Mult))
    return a + b + 1, max(d, h) + 1, x or y


def read_statements(source, names):
    assert 1 <= len(names) <= 10 and len(set(names)) == len(names)
    assert source.isascii() and len(source) <= 1024
    body = ast.parse(source).body
    assert len(body) == len(source.splitlines()) <= 12
    count = 0
    statements = []
    for line in body:
        if isinstance(line, ast.Assign):
            assert len(line.targets) == 1
            target = line.targets[0]
            op = None
        else:
            assert isinstance(line, ast.AugAssign)
            target = line.target
            op = type(line.op)
        if isinstance(target, ast.Tuple):
            left = tuple(part.id for part in target.elts)
            right = tuple(line.value.elts)
        else:
            left, right = (target.id,), (line.value,)
        assert len(left) == len(set(left)) == len(right)
        assert all(key in names for key in left)
        for node in right:
            size, depth, variable = inspect_expr(node, names)
            assert size <= 48 and depth <= 16
            assert op is not ast.Mult or not variable
            count += size
        statements.append((left, op, right))
    assert count <= 200
    return statements


def scalar_history(statements, names, values):
    state = dict(zip(names, values))

    def scalar(node):
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.Name):
            return state[node.id]
        if isinstance(node, ast.UnaryOp):
            return -scalar(node.operand)
        return OPS[type(node.op)](scalar(node.left), scalar(node.right))

    history = []
    for targets, op, expressions in statements:
        pending = [scalar(node) for node in expressions]
        if op is not None:
            pending[0] = OPS[op](state[targets[0]], pending[0])
        state.update(zip(targets, pending))
        history.append(tuple(state[name] for name in names))
    return history


def verify(source, names):
    statements = read_statements(source, names)
    d = len(names)
    zero = scalar_history(statements, names, (0,) * d)
    units = [scalar_history(statements, names, tuple(int(i == j) for j in range(d)))
             for i in range(d)]
    # The offset is the image of zero. Unit images minus that offset
    # recover the columns independently at every statement boundary.
    for k, offsets in enumerate(zero):
        expected = tuple(tuple(path[k][j] - b for path in units) + (b,)
                         for j, b in enumerate(offsets))
        assert all(abs(c) <= 1000000 for row in expected for c in row)
    matrix = parse(source, names)
    assert type(matrix) is tuple and len(matrix) == d
    assert all(type(row) is tuple and len(row) == d + 1 and
               all(type(c) is int for c in row) for row in matrix)
    assert matrix == expected, (source, names, matrix, expected)
    probe = tuple((i + 1) * (-711 if i % 2 else 301) for i in range(d))
    image = tuple(sum(c*x for c, x in zip(row, probe)) + row[-1] for row in matrix)
    assert image == scalar_history(statements, names, probe)[-1]


def generated(rng, names, trial):
    lines = []
    for i in range(1 + trial % 6):
        a = rng.choice(names)
        b = rng.choice([v for v in names if v != a] or [a])
        c = rng.choice(names)
        k = rng.randrange(-9, 10)
        kind = (trial + 3*i) % 11
        if kind == 0 and a != b:
            line = f"{a}, {b} = {b}, {a}"
        elif kind == 1 and a != b:
            line = f"{a},{b} = {b}+{c}, {a}-{c}"
        elif kind == 2:
            line = f"{a} += {b} - {k}"
        elif kind == 3:
            line = f"{a} -= -3 * ({b} + 2)"
        elif kind == 4:
            line = f"{a} *= 2 - 5"
        elif kind == 5:
            line = f"{a} = {b} - ({c} + 2*({a}-3)) + 1"
        elif kind == 6:
            line = f"{a} = (1 - 1) * ({a} + {b} - 5)"
        elif kind == 7:
            line = f"{a} = {a} * (2 - 1 * 3) - {b} * -2 + {k}"
        elif kind == 8:
            line = f"{a} = ({a}+1) - ({a}+1) + {b}"
        elif kind == 9:
            line = f"{a} = {k}"
        else:
            line = f"{a} = {c}"
        lines.append(line if rng.randrange(2) else line.replace(" ", ""))
    return "\n".join(lines)


def main():
    pool = ("a", "A", "a1", "A1", "a_1", "carry_7", "Units", "x9_", "zz", "R")
    rng = Random(733103)
    for trial in range(440):
        names = tuple(rng.sample(pool, 1 + trial % 10))
        verify(generated(rng, names, trial), names)

    verify("x += 2\ny += x", ("x", "y"))
    verify("x, y = x+2, y+x", ("x", "y"))
    verify(",".join(pool) + " = " + ",".join(reversed(pool)), pool)
    verify("x = -1000000*x + 1000000\ny = -1000000 + 1000000*y", ("y", "x"))
    verify("x=(65536*65536)*x-x*65536*65536+y\ny*=(-3-2)*-2", ("x", "y"))
    verify("x = ((x-y)*1000000*1000000 - (x-y)*1000000*1000000) + y", ("x", "y"))
    verify("x=2*(3+(y-1)*-4)-z*2+(((1-3)*(x+y)))", ("z", "x", "y"))
    verify("x = " + "1+(" * 15 + "y" + ")" * 15, ("x", "y"))
    verify("x" + " " * 1021 + "=1", ("x",))
    verify("\n".join(("x+=-1", "y-=x--2", "x,y=y,x") * 4), ("x", "y"))
    verify("a=-1000000-1000000*(" + "+".join(pool) + ")\nA1,a,carry_7=a,A,a_1", pool)
    verify("x=x-y+z-3\nx,y,z=2*z-x,x+3,y-x\ny*=(-4-1)\ny,x=x-3,y*2", ("x", "y", "z"))
    huge = "*".join(["1000000"] * 8)
    verify(f"x=({huge})*x-x*({huge})-y-1", ("x", "y"))
    print("Verified 440 generated blocks and thirteen boundary examples")


if __name__ == "__main__":
    main()
