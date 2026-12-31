"""Compare the reader with Python syntax trees, without running the sums."""

import ast
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reader import parse


ARITH = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}
COMPARE = {ast.Lt: "<", ast.LtE: "<=", ast.Eq: "==", ast.NotEq: "!=", ast.GtE: ">=", ast.Gt: ">"}


class Coefficients(ast.NodeVisitor):
    def __init__(self):
        self.names = []

    def visit_Name(self, node):
        if node.id != "x":
            self.names.append(node.id)


def reference(node, bindings):
    if isinstance(node, ast.Name):
        return "x" if node.id == "x" else bindings[node.id]
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        return -node.operand.value
    if isinstance(node, ast.BinOp):
        return ARITH[type(node.op)], reference(node.left, bindings), reference(node.right, bindings)
    assert isinstance(node, ast.IfExp)
    test = node.test
    assert len(test.ops) == 1 and test.comparators[0].value == 0
    coefficients = Coefficients()
    coefficients.visit(test.left)
    a, b, c = coefficients.names
    assert len({a, b, c}) == 3
    return (
        "if", COMPARE[type(test.ops[0])], bindings[a], bindings[b], bindings[c],
        reference(node.body, bindings), reference(node.orelse, bindings),
    )


def identical(got, wanted):
    if type(got) is not type(wanted):
        return False
    if type(wanted) is tuple:
        return len(got) == len(wanted) and all(identical(x, y) for x, y in zip(got, wanted))
    return got == wanted


def dimensions(tree):
    if type(tree) is not tuple:
        return 1, 1, int(tree == "x")
    left, right = tree[-2:]
    n1, h1, d1 = dimensions(left)
    n2, h2, d2 = dimensions(right)
    degree = d1 + d2 if tree[0] == "*" else max(d1, d2)
    return 1 + n1 + n2, 1 + max(h1, h2), degree


def check(source, index):
    assert source.isascii() and len(source) <= 1024 and "\n" not in source
    expression = ast.parse(source).body[0].value.args[0].elt
    names = {v.id for v in ast.walk(expression) if isinstance(v, ast.Name) and v.id != "x"}
    coefficients = set()
    for node in ast.walk(expression):
        if isinstance(node, ast.IfExp):
            visitor = Coefficients()
            visitor.visit(node.test.left)
            coefficients.update(visitor.names)
    assert len(names) < 64
    limits = (10**30, -10**30, 0, 1, -1, 7301)
    prices = (1000000, 0, 81, -1000000, -3)
    for sign in (1, -1):
        bindings = {"n": (0, 1, 731, 10**15)[index % 4]}
        for j, name in enumerate(sorted(names)):
            values = limits if name in coefficients else prices
            bindings[name] = sign * values[(index + j) % len(values)]
        before = bindings.copy()
        expected = bindings["n"], reference(expression, bindings)
        count, depth, degree = dimensions(expected[1])
        assert count <= 95 and depth <= 24 and degree <= 8
        actual = parse(source, bindings)
        assert bindings == before
        assert identical(actual, expected), (source, actual, expected)
    return len(bindings)


def examples():
    # Each pattern is input data. The two markers select comparison signs.
    patterns = (
        "-1000000 if a*x*x+b*x+c?0 else 1000000",
        "4*x+offset if a*x*x+b*x+c?0 else rate",
        "x*(x-(-12))+(peak if first*x*x+second*x+third?0 else -5)*units-x",
        "((x*-7 if (a*x*x+b*x+c?0) else 0)+carry)*(x+4)",
        "x-3-2*(x+4) if (((a*x)*x)+(b*x)+c)?(0) else x-(3-2)*x",
        "x if a*x*x+b*x+c?0 else rate if d*x*x+e*x+f@0 else late",
        "(cost if a*x*x+b*x+c?0 else extra) if d*x*x+e*x+f@0 else (x if g*x*x+h*x+j?0 else extra)",
        "(x*x*x*x if a*x*x+b*x+c?0 else -4)*(x*x*x*x if d*x*x+e*x+f@0 else x)",
        "0*(x+fee)+x-x if a*x*x+b*x+c?0 else 1*0+-0",
        "forecaster_2*3-charge1*x if rateA*x*x+factor_2*x+surcharge?0 else xlease+ifLimit-elseFee",
        "(-7-(-8))*x if ((a*x*x+b*x+c)?0) else x--9*-4+tag",
        "((x if (aa*x*x+bb*x+cc?0) else (rate-(x-1)))+(x if dd*x*x+ee*x+ff@0 else 0))*k",
    )
    operators = tuple(COMPARE.values())
    for pattern in patterns:
        for j, op in enumerate(operators):
            body = pattern.replace("?", op).replace("@", operators[(j + 1) % 6])
            yield "sum(" + body + " for x in range(n))"
            yield "sum (" + body.replace("*", " * ") + " for x in range(n) )"
            yield "sum((" + body.replace("+", " +  ") + ")for x in range ( n ))"
            yield "sum(  " + body.replace("-", "- ") + "   for  x  in range(n))"
            yield "sum(((" + body.replace(op, " " + op + " ", 1) + ")) for x in range(n))"
            yield "sum ( (" + body.replace(") if ", ")if ").replace(" else (", " else(") + " ) for x in range (n) )"


def boundary_checks():
    # 48 price leaves, 15 coefficient names and the range stop.
    longest = (
        "sum((p1+p2+p3+p4+p5 if a1*x*x+b1*x+c1<0 else p6+p7+p8+p9+p10)"
        "+(p11+p12+p13+p14+p15 if a2*x*x+b2*x+c2==0 else p16+p17+p18+p19+p20)"
        "+(p21+p22+p23+p24+p25 if a3*x*x+b3*x+c3>0 else p26+p27+p28+p29+p30)"
        "+(p31+p32+p33+p34+p35 if a4*x*x+b4*x+c4!=0 else p36+p37+p38+p39+p40)"
        "+(p41+p42+p43+p44 if a5*x*x+b5*x+c5>=0 else p45+p46+p47+p48)"
        " for x in range(n))"
    )
    padded = longest.replace(" for x", " " * (1024 - len(longest)) + " for x")
    assert len(padded) == 1024 and check(padded, 3) == 64
    # A left-associated chain reaches tree depth 24 despite redundant groups.
    chain = "x-" * 22 + "x if a*x*x+b*x+c>=0 else -1"
    check("sum(" + "(" * 130 + chain + ")" * 130 + " for x in range(n))", 0)
    # The alternative, unlike an arithmetic right operand, can consume
    # another full conditional all the way down to the depth limit.
    chain = "x if a*x*x+b*x+c>=0 else " * 23 + "-7"
    check("sum(" + chain + " for x in range(n))", 1)
    source = "sum((x--2*fee if a*x*x+b*x+c<0 else -7) for x in range(n))"
    params = {"n": 10**15, "a": 10**30, "b": -10**30, "c": 0, "fee": -23}
    expected = (10**15, ("if", "<", 10**30, -10**30, 0, ("-", "x", ("*", -2, -23)), -7))
    assert identical(parse(source, params), expected)


if __name__ == "__main__":
    sources = tuple(examples())
    assert len(set(sources)) == len(sources) == 432
    for index, example in enumerate(sources):
        check(example, index)
    boundary_checks()
    print("Verified 432 distinct expressions under both signs and four boundary cases")
