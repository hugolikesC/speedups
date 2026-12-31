"""Independent arithmetic checks at zero, the unit vectors and a signed input."""

import ast
from operator import add, mul, sub
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from reader import parse


def scalar(node, state):
    if isinstance(node, ast.Name):
        return state[node.id]
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        return -node.operand.value
    a = scalar(node.left, state)
    b = scalar(node.right, state)
    if isinstance(node.op, ast.Add):
        return a + b
    if isinstance(node.op, ast.Sub):
        return a - b
    assert isinstance(node.op, ast.Mult)
    return a * b


def validate_expr(node):
    if isinstance(node, ast.Name):
        return 1, 1, False
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and 0 <= node.value <= 1000000
        return 1, 1, True
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        validate_expr(node.operand)
        return 2, 2, True
    assert isinstance(node, ast.BinOp)
    a, h, fixed_a = validate_expr(node.left)
    b, k, fixed_b = validate_expr(node.right)
    if isinstance(node.op, ast.Mult):
        assert fixed_a or fixed_b
    return a + b + 1, max(h, k) + 1, fixed_a and fixed_b


def verify(source, names):
    assert source.isascii() and len(source) <= 1024
    lines = ast.parse(source).body
    assert 1 <= len(lines) <= 12
    d = len(names)
    # Each dictionary holds ordinary scalars for one independent input.
    inputs = [(0,) * d]
    inputs.extend(tuple(int(j == i) for j in range(d)) for i in range(d))
    inputs.append(tuple((-1)**i * (10000 + 3 * i) for i in range(d)))
    states = [dict(zip(names, vector)) for vector in inputs]
    nodes = 0
    operations = {ast.Add: add, ast.Sub: sub, ast.Mult: mul}
    for line in lines:
        if isinstance(line, ast.AugAssign):
            targets = [line.target.id]
            rhs = [line.value]
            operation = operations[type(line.op)]
        else:
            assert isinstance(line, ast.Assign)
            target, = line.targets
            if isinstance(target, ast.Tuple):
                targets = [entry.id for entry in target.elts]
                rhs = line.value.elts
            else:
                targets = [target.id]
                rhs = [line.value]
            operation = None
        assert len(set(targets)) == len(rhs) == len(targets)
        for expr in rhs:
            count, depth, fixed = validate_expr(expr)
            assert count <= 48 and depth <= 16
            assert operation is not mul or fixed
            nodes += count
        for state in states:
            result = tuple(scalar(expr, state) for expr in rhs)
            if operation is None:
                state.update(zip(targets, result))
            else:
                name, = targets
                state[name] = operation(state[name], result[0])
        for name in targets:
            offset = states[0][name]
            assert abs(offset) <= 1000000
            assert all(abs(s[name] - offset) <= 1000000 for s in states[1:-1])

    assert nodes <= 200
    actual = parse(source, names)
    assert type(actual) is tuple and len(actual) == d
    for name, row in zip(names, actual):
        assert type(row) is tuple and len(row) == d + 1
        assert all(type(x) is int for x in row)
        base = states[0][name]
        expected = tuple(s[name] - base for s in states[1:-1]) + (base,)
        assert row == expected, (source, names, name, row, expected)
        predicted = row[-1] + sum(x * y for x, y in zip(row, inputs[-1]))
        assert predicted == states[-1][name]


def check():
    verify("x += 2\ny += x", ("x", "y"))
    verify("x, y = x+2, y+x", ("x", "y"))
    verify("x, y = y, x\nx -= -3\ny *= (2 - 3)", ("y", "x"))
    verify("price2 = -1000000*price2-1000000\nprice2 *= -1", ("price2",))
    verify("X = 0\nX, y = y, X\ny += (X)\nX = ((7))", ("X", "y"))
    verify("x, y = 1000000*x-1000000*y+-1000000, -1000000*x+1000000*y+1000000",
           ("x", "y"))
    verify("x = (1000000*1000000*1000000)*x-x*(1000000*1000000*1000000)+3*y--7",
           ("x", "y"))
    verify("z = x*-2 - (y-(z--5)) * -3\nx *= -1*(4-2)\ny = 0*(z + 19) + -9",
           ("x", "z", "y"))
    # One expression fills the depth and node limits.
    verify("r_1=(r_1+1+2+3+4+5+6+7+8+9+10+11+12+13+14)-(-1+2+3+4+5+6+7+8+9)",
           ("r_1",))
    # The product outgrows a whole packed row before multiplying by zero.
    verify("amount = 1000000*1000000*1000000*amount*1000000*1000000*0+amount--1",
           ("amount",))
    verify("net, net_1, net_12, Net = net_12,Net - -2, net, net_1\n"
           "net_1  +=  2 * (net_12 - Net)\nnet_12 = -0",
           ("net_1", "net_12", "Net", "net"))
    verify("a = 1000000*(a-b+c-d+e-f+g-h+i-j-1)\n"
           "b = -1000000*(b+c+d+e+f+g+h+i+j+1)",
           ("a", "b", "c", "d", "e", "f", "g", "h", "i", "j"))
    verify("a,b,c,d,e,f,g,h,i,j = b,c,d,e,f,g,h,i,j,a\n"
           "j+=i\ni -= h\nh *= -2\ng = (f)\nf += -17\ne=a+2*b\n"
           "d*=0\nc,b = b, c\na = 56\nj *= (3-1)\ne -= d",
           ("j", "e", "a", "d", "h", "b", "f", "g", "c", "i"))

    statements = (
        "x,y=y,x", "x, y, z = z, x, y", "y,z = z + y, x - z",
        "z, x = x + -1, y*(3-5)", "x+=2", "y -= x - (-3)", "z+=x",
        "x = z * (2 - 1) - y", "z = -1*y + 1", "z *= -1", "z*=(1-3)",
        "x *= (1-1)", "x = 0", "y = -4", "y = 3*(x-y-(z+2))",
        "x=2*-2*z+y", "z-=x--2", "z = (x-y) * (-1+2*2) - z",
        "x= (3*(z-y) - 2*(z-y)) + 1", "x, z = (x + z), (y-x)",
        "y*= (4-5) * -2", "y = y - y + x * (3-1)", "z = x * -2 * -1",
    )
    rng = Random(71720)
    fields = ("x", "y", "z", "tax", "rate", "g7", "hours", "units", "shift", "net_2")
    examples = set()
    while len(examples) < 420:
        block = "\n".join(rng.choice(statements) for _ in range(rng.randrange(2, 7)))
        dimension = 3 + len(examples) % 8
        names = tuple(rng.sample(fields[:dimension], dimension))
        if block not in examples:
            verify(block, names)
            examples.add(block)


if __name__ == "__main__":
    check()
