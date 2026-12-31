"""Compare the restricted reader with an independent traversal of Python syntax."""

import ast
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reader import parse


def reference(source, directions):
    gen = ast.parse(source.strip(), mode="eval").body.args[0]
    rows = {loop.target.id: i for i, loop in enumerate(gen.generators)}
    names = tuple(loop.iter.id for loop in gen.generators)
    operators = {ast.Eq: ("==", "=="), ast.NotEq: ("!=", "!="),
                 ast.Lt: ("<", ">"), ast.Gt: (">", "<"),
                 ast.LtE: ("<=", ">="), ast.GtE: (">=", "<=")}
    edges = []
    for child, loop in enumerate(gen.generators[1:], 1):
        if not loop.ifs:
            edges.append((0, 0, "*", 0))
            continue
        test, = loop.ifs
        x, y = test.left, test.comparators[0]
        i, j = rows[x.value.id], rows[y.value.id]
        assert min(i, j) < child == max(i, j)
        directions.add((type(test.ops[0]), i > j))
        op = operators[type(test.ops[0])][i > j]
        earlier, later = (x, y) if i < j else (y, x)
        edges.append((min(i, j), earlier.slice.value, op, later.slice.value))

    def visit(node):
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.UnaryOp):
            assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
            return -node.operand.value
        if isinstance(node, ast.Subscript):
            return ("col", rows[node.value.id], node.slice.value)
        op = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}[type(node.op)]
        return (op, visit(node.left), visit(node.right))

    return (names, tuple(edges), visit(gen.elt)), ast.dump(gen.elt)


def dimensions(expr):
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, a, b = expr
    if op == "col":
        assert type(a) is type(b) is int and 0 <= b <= 3
        return 1, 1, 1
    nl, dl, tl = dimensions(a)
    nr, dr, tr = dimensions(b)
    return nl + nr + 1, max(dl, dr) + 1, tl * tr if op == "*" else tl + tr


def queries():
    yield "sum(0 for item in items)"
    yield "sum( - 0 for item in items )"
    yield "  sum    ( - 1000000 - - 1000000 for x in X ) "
    yield "sum(1000000*(0-1)-0+0 for r in R)"
    yield "sum(5-4-3-2-1 for r in R)"
    yield "sum(5-(4-(3-(2-1))) for r in R)"
    yield "sum(z[0]*z[0]*(z[0]*z[0])for z in Z)"
    yield "sum((x[1]-y[2])*2 for x in orders for y in lots if y[3] > x[0])"
    yield "sum(abcfor     [ 3 ]* abcfor [2] - afor   [ 1 ]for abcfor in Xfor for afor in T if afor [0] >= abcfor [ 3 ])"
    yield "sum((- 7)for u in T for v in V if u [ 0 ]!=v[2]for w in W if w[0] <u[1])"
    yield "sum((r[1]-0)*0-(-0-(0*-2)) for r in R)"
    yield "sum(a9for [0]+forfor [ 2 ]for a9for in beforefor for forfor in Tin)"
    yield "sum(x[1]for x in X for a in A for b in B for c in C for d in D for e in E for f in F for g in G)"
    yield "sum(-6 for x in A for y in B if x[1]<=y[0]for z in C if y[1]!=z[0])"
    yield "sum((0-x[0])*(0-y[1])*(0-x[2])*(0-y[3])*(0-x[1])*(0-y[2]) for x in A for y in B)"
    nested = "z[0]"
    for _ in range(31):
        nested = "z[1]-(" + nested + ")"
    yield "sum(" + nested + " for z in Z)"
    terms = ["z[0]"] * 48
    while len(terms) > 1:
        terms = ["(" + "+".join(terms[i:i + 2]) + ")" for i in range(0, len(terms), 2)]
    yield "sum(" + terms[0] + " for z in Z)"
    padded = "sum((x[3]-7) for x in samples)"
    yield padded.replace("for ", "for " + " " * (1024 - len(padded)))

    row = ("Root9for", "inside", "ifAlias", "B_3", "forEach", "R6for", "u", "a_")
    table = ("Orders", "Stock_for", "Bins", "Codes2", "Alfa", "Beta", "GaMma", "Delta")
    comparisons = ("==", "!=", "<", "<=", ">", ">=")
    for i in range(336):
        count = 2 + (i // 12) % 7
        a = f"{row[0]}[{i % 4}]"
        b = f"{row[count - 1]}[{(i + 1) % 4}]"
        c = f"{row[i % count]}[{(i + 2) % 4}]"
        value = str(100 + i)
        arithmetic = (
            f"{a}-{value}-{b}",
            f"{b}-({value}-{a})",
            f"{a}+{b}*{value}*{c}",
            f"({a}+{b})*({value}-{c})",
            f"-{value}*({a}--3)+{b}",
            f"0*({a}-{value})+-0",
            f"{value}*({a}*({b}+{c})-{b})",
            f"({b}*{a}-{value})*({c}+({b}-{a}))",
            f"({value}-({b}+{a}))*-9+{a}*{a}",
            f"(({value}+{c})*({a}-{c})-2)*({b}--4)",
            f"({a}*{value}*{b})*({c}*({value}*{c}))",
        )[i % 11]
        clauses = []
        for j in range(count):
            part = f"for {row[j]} in {table[j]}"
            if j and (j == 1 or (i + j) % 4):
                parent = (i * 5 + 1) % j
                left = f"{row[parent]}[{(i + j) % 4}]"
                right = f"{row[j]}[{(i + 2 * j) % 4}]"
                if (i // 6) % 2:
                    left, right = right, left
                op = comparisons[(i + j - 1) % 6]
                part += " if " + left + op + right
            clauses.append(part)
        query = "sum(" + arithmetic + " " + " ".join(clauses) + ")"
        style = i % 5
        if style == 1:
            query = query.replace("] for ", "]for ").replace(") for ", ")for ")
        elif style == 2:
            query = query.replace(" ", "   ").replace("[", " [ ").replace("]", " ] ")
        elif style == 3:
            query = query.replace("(", " ( ").replace(")", " ) ").replace("-", " - ")
        elif style == 4:
            query = query.replace(" in ", "  in   ").replace(" for ", "    for  ").replace(" if ", " if    ")
        yield query


def check():
    distinct = set()
    lengths = set()
    directions = set()
    for source in queries():
        assert source.isascii() and len(source) <= 1024
        expected, formula = reference(source, directions)
        actual = parse(source)
        assert actual == expected, (source, expected, actual)
        assert type(actual) is tuple and all(type(part) is tuple for part in actual[:2])
        assert all(type(name) is str for name in actual[0])
        for edge in actual[1]:
            assert type(edge) is tuple and tuple(map(type, edge)) == (int, int, str, int)
        n, d, t = dimensions(actual[2])
        assert n <= 95 and d <= 32 and t <= 64
        distinct.add(formula)
        lengths.add(len(actual[0]))
    assert len(distinct) >= 250 and lengths == set(range(1, 9))
    assert len(directions) == 12
    print(len(distinct), "different formula trees checked")


if __name__ == "__main__":
    check()
