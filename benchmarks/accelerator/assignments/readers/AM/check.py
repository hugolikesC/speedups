"""Verify the reader by interpreting arithmetic on zero and unit inputs."""

import ast
import builtins
import keyword
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reader import parse


def numeric(node, state):
    if isinstance(node, ast.Name):
        return state[node.id]
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.UnaryOp):
        return -node.operand.value
    return arithmetic(node.op, numeric(node.left, state), numeric(node.right, state))


def arithmetic(op, a, b):
    if isinstance(op, ast.Add):
        return a + b
    if isinstance(op, ast.Sub):
        return a - b
    assert isinstance(op, ast.Mult)
    return a * b


def validate_expr(node, names):
    if isinstance(node, ast.Name):
        assert node.id in names
        return 1, 1, True
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and 0 <= node.value <= 1000000
        return 1, 1, False
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        validate_expr(node.operand, names)
        return 2, 2, False
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    n, h, a = validate_expr(node.left, names)
    m, k, b = validate_expr(node.right, names)
    assert not (isinstance(node.op, ast.Mult) and a and b)
    return n + m + 1, max(h, k) + 1, a or b


def oracle(source, names):
    assert 1 <= len(names) <= 10 and len(set(names)) == len(names)
    for name in names:
        assert name.isascii() and name[0].isalpha() and name.isidentifier()
        assert not keyword.iskeyword(name) and not keyword.issoftkeyword(name)
        assert name not in vars(builtins)
    assert source.isascii() and len(source) <= 1024
    assert all(c.isalnum() or c in '_ (),+-*=\n' for c in source)
    assert all(line and not line.startswith(' ') for line in source.split('\n'))
    statements = ast.parse(source).body
    assert 1 <= len(statements) <= 12
    # Keep independent numerical states for the zero vector and each unit.
    states = [dict.fromkeys(names, 0)]
    for name in names:
        unit = dict.fromkeys(names, 0)
        unit[name] = 1
        states.append(unit)
    nodes = 0
    for stmt in statements:
        augmented = isinstance(stmt, ast.AugAssign)
        if augmented:
            assert isinstance(stmt.op, (ast.Add, ast.Sub, ast.Mult))
            targets, expressions = [stmt.target.id], [stmt.value]
        else:
            assert isinstance(stmt, ast.Assign)
            left, = stmt.targets
            if isinstance(left, ast.Tuple):
                targets = [t.id for t in left.elts]
                expressions = stmt.value.elts
                assert 2 <= len(targets) <= 10
            else:
                targets, expressions = [left.id], [stmt.value]
        assert set(targets) <= set(names)
        assert len(targets) == len(set(targets)) == len(expressions)
        for node in expressions:
            count, depth, uses_name = validate_expr(node, names)
            assert count <= 48 and depth <= 16
            if augmented and isinstance(stmt.op, ast.Mult):
                assert not uses_name
            nodes += count
        for state in states:
            pending = [numeric(node, state) for node in expressions]
            if augmented:
                pending[0] = arithmetic(stmt.op, state[targets[0]], pending[0])
            for name, value in zip(targets, pending):
                state[name] = value
        rows = []
        for name in names:
            offset = states[0][name]
            row = tuple(s[name] - offset for s in states[1:]) + (offset,)
            assert all(abs(value) <= 1000000 for value in row)
            rows.append(row)
    assert nodes <= 200
    return tuple(rows)


def verify(source, names):
    expected = oracle(source, names)
    result = parse(source, names)
    assert type(result) is tuple and result == expected, (source, names, result, expected)
    assert all(type(row) is tuple and all(type(v) is int for v in row) for row in result)


def examples():
    rng = Random(50431)
    pool = ('width', 'x2', 'q', 'pad_3', 'height', 'X', 'z9', 'scale', 'dx', 'dy')
    for trial in range(480):
        names = tuple(rng.sample(pool, 1 + trial % 10))
        lines = []
        for _ in range(rng.randint(1, 6)):
            a, b, c = (rng.choice(names) for _ in range(3))
            p, q = rng.randint(-2, 2), rng.randint(-2, 2)
            kind = rng.randrange(10)
            if kind == 0:
                line = f'{a} = {p}'
            elif kind == 1:
                line = f'{a} += {b} - {q}'
            elif kind == 2:
                line = f'{a} -= {p} * ({b} + {q})'
            elif kind == 3:
                line = f'{a} *= ({p} - {q})'
            elif kind == 4:
                line = f'{a}=({b}-{c})*({p}+1)+{q}'
            elif kind == 5:
                line = f'{a} = {p}*{b} - {c}*{q} + -2'
            elif kind == 6:
                line = f'{a} = {q} - -2*{b} - {b}*2'
            elif kind == 7:
                line = f'{a} += -1 * ({b} - ({c} - {q}))'
            elif kind == 8 and len(names) > 1:
                lhs = rng.sample(names, rng.randint(2, min(len(names), 4)))
                rhs = [f'{name}+{p}' for name in reversed(lhs)]
                line = ', '.join(lhs) + ' = ' + ', '.join(rhs)
            else:
                line = f'{a}  =  {c}'
            lines.append(line)
        yield '\n'.join(lines), names


def main():
    pair = ('x', 'y')
    all_names = tuple('abcdefghij')
    # Each long sum contains 23 variable leaves, a negated literal and
    # 23 additions. Left association gives depth 16 at the final addition.
    long_sum = 'x=' + '+'.join(['x'] * 15) + '+(' + 'x+' * 8 + '-1)'
    long_expr = ast.parse(long_sum).body[0].value
    assert validate_expr(long_expr, pair) == (48, 16, True)
    wide = '1000000*' * 10
    edges = [
        ('x, y = y, x', pair),
        ('x += 2\ny += x', pair),
        ('x, y = x+2, y+x', pair),
        ('x, y = -1000000*x+1000000*y-1000000, 1000000*x-1000000*y+1000000', pair),
        ('x=1000000*1000000*(x-y) - (x-y)*1000000*1000000 + y - 9', pair),
        ('x*=((1000000*1000000) - 999999*1000000)\ny -= x', pair),
        ('x=3\nx+=x\ny=x-y\nx*=0\nx-=y\ny=x', pair),
        ('x = 2*(-3*(y+x)-x) - -2*(x - -1)', pair),
        ('x = (y - y) * (-2 - 3) + -1000000', pair),
        ('x = -1\nx *= -1\nx -= -2', ('x',)),
        ('x = -2 * -3 * -4 + 5 * (6 - 7)', ('x',)),
        ('x=' + wide + 'x-' + wide + 'x+y', pair),
        ('x =' + ' ' * 1020 + 'x', pair),
        ('x, y = (y + -2), ((x - -3))\ny *= (2 - 4) * (3 + -2)', pair),
        ('\n'.join([long_sum]*4 + ['y=0']*8), pair),
        ('x = 1000000\ny = x + y - 1000000\nx = y - x', pair),
        ('x = 7*y + 2\ny = x - 1\nx = y - 1', pair),
        ('a,b,c,d,e,f,g,h,i,j=j,i,h,g,f,e,d,c,b,a', all_names),
        ('j=1000000*a-1000000*b+c-d+e-f+g-h+i-1000000*j-1000000', all_names),
        ('\n'.join(['x,y=y,x+1'] * 12), pair),
    ]
    for source, names in edges:
        verify(source, names)
    unique = set(examples())
    assert len(unique) >= 300
    for source, names in examples():
        verify(source, names)
    print("Verified", len(unique), "distinct generated blocks and", len(edges), "targeted blocks")


if __name__ == '__main__':
    main()
