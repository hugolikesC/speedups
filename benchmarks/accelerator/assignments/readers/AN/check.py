"""Compare affine rows with independent pointwise arithmetic on syntax trees."""

import ast
from itertools import product
from pathlib import Path
import sys


sys.path.insert(0, str(Path(__file__).resolve().parent))
from reader import parse


def combine(op, a, b):
    if isinstance(op, ast.Add):
        return a + b
    if isinstance(op, ast.Sub):
        return a - b
    assert isinstance(op, ast.Mult)
    return a * b


def scalar(node, state):
    if isinstance(node, ast.Name):
        return state[node.id]
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and 0 <= node.value <= 1000000
        return node.value
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        return -scalar(node.operand, state)
    assert isinstance(node, ast.BinOp)
    return combine(node.op, scalar(node.left, state), scalar(node.right, state))


def trajectory(tree, names, vector):
    state = dict(zip(names, vector))
    history = []
    for line in tree.body:
        if isinstance(line, ast.AugAssign):
            key = line.target.id
            state[key] = combine(line.op, state[key], scalar(line.value, state))
        else:
            assert isinstance(line, ast.Assign) and len(line.targets) == 1
            target = line.targets[0]
            if isinstance(target, ast.Tuple):
                values = [scalar(x, state) for x in line.value.elts]
                assert len(values) == len(target.elts)
                for key, value in zip(target.elts, values):
                    state[key.id] = value
            else:
                state[target.id] = scalar(line.value, state)
        history.append(tuple(state[name] for name in names))
    return history


def verify(source, names):
    tree = ast.parse(source)
    assert len(source) <= 1024 and 1 <= len(tree.body) <= 12
    d = len(names)
    points = [(0,) * d]
    for j in range(d):
        points.append(tuple(int(i == j) for i in range(d)))
    histories = [trajectory(tree, names, vector) for vector in points]
    for origin, *columns in zip(*histories):
        expected = tuple(
            tuple(col[i] - origin[i] for col in columns) + (origin[i],)
            for i in range(d)
        )
        assert all(abs(c) <= 1000000 for row in expected for c in row)

    actual = parse(source, names)
    assert type(actual) is tuple and len(actual) == d
    for row in actual:
        assert type(row) is tuple and len(row) == d + 1
        assert all(type(c) is int for c in row)
    assert actual == expected, (source, names, actual, expected)
    probe = tuple((i + 5) * (-7 if i % 2 else 11) for i in range(d))
    predicted = tuple(row[-1] + sum(a * b for a, b in zip(row, probe)) for row in actual)
    assert predicted == trajectory(tree, names, probe)[-1]


def combinations():
    beginnings = (
        "x, x2 = x2, x",
        "tax_base = -17",
        "Y-=x2",
        "x += 3",
        "x2 *= (2 - 5)",
        "Y, x, tax_base = tax_base, Y, x2",
        "x = x2 - x2",
        "tax_base=0",
    )
    middles = (
        "x2 = (x + Y) * (-2 + 3 * 2)",
        "Y = x2 - x * 4 + tax_base",
        "x, x2 = x + 1, x + x2",
        "tax_base -= -4 * (x2 - Y)",
        "x = -7 + (x2 - (tax_base + 2 * Y)) * -2",
        "x2 = (x + tax_base) * (2 - 2) + Y",
        "tax_base += (x2 + x) - (x + x2)",
        "x, Y, x2, tax_base = Y, x2, tax_base, x",
        "Y *= 2 * (4 - 7) - -1",
        "x2 = 3*-4-x--2",
    )
    endings = (
        "x *= -1",
        "x2 = x",
        "Y, x = x2 - 1, Y + 4",
        "tax_base += x * 3 - x2",
        "x -= x",
    )
    for lines in product(beginnings, middles, endings):
        verify("\n".join(lines), ("tax_base", "x", "Y", "x2"))


def boundaries():
    names = ("x", "y")
    assert parse("x += 2\ny += x", names) == ((1, 0, 2), (1, 1, 2))
    assert parse("x, y = x+2, y+x", names) == ((1, 0, 2), (1, 1, 0))
    for source in (
        "x=0", "x=x", "x=-1000000", "x=-1000000*x+1000000",
        "x*= - 2\nx+= - 7\nx-=x", "x = 1\nx *= 1000 * 1000",
        "x = (x + 1) * (2 * 3 - (7 - 1))",
        "x+=1\nx-=2\nx+=3\nx-=4\nx+=5\nx-=6\nx+=7\nx-=8\nx+=9\nx-=10\nx+=11\nx-=12",
    ):
        verify(source, ("x",))

    # A coefficient briefly equals an entire digit base. A second case
    # exceeds multiple digit widths before the large terms cancel.
    for source in (
        "x = 65536*65536*(x-y) - 65536*(65536*x-65536*y) + y",
        "y = x*1000000*1000000*1000000*1000000 - (1000000*1000000)*(x*1000000*1000000) - 1",
        "x, y = -1000000*x+1000000*y-1000000, 1000000*x-1000000*y+1000000",
        "x=-5\ny=x\nx,y=y-x,x+y\ny*=0",
        "x=- 3   *  (y - 7)\ny = x*-1",
        "x= -1000000\ny -= y + x",
    ):
        verify(source, names)

    all_names = ("a", "b", "c", "d", "e", "f", "g", "h", "i", "j")
    for size in range(2, 11):
        verify("a, b = 2*b - a, b - 3*a", all_names[:size])
    verify(
        "a,b,c,d,e,f,g,h,i,j = j,i,h,g,f,e,d,c,b,a\n"
        "j -= b - 9\n"
        "a = a-b+c-d+e-f+g-h+i-j-100",
        all_names,
    )
    verify(
        "a,b = -1000000*(a+b+c+d+e+f+g+h+i+j)-1000000,"
        "1000000*(a+b+c+d+e+f+g+h+i+j)+1000000",
        all_names,
    )
    verify(
        "j = a*65536*65536*65536*65536*65536*65536"
        " - (65536*65536*65536)*(65536*65536*65536*a) + j - 1",
        all_names,
    )


if __name__ == "__main__":
    combinations()
    boundaries()
