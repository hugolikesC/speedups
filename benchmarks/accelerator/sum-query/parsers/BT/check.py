"""Compare the restricted reader with Python's independent syntax tree."""

import ast
from itertools import product
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reader import parse


def reference(source):
    call = ast.parse(source.strip(), mode="eval").body
    assert isinstance(call, ast.Call) and call.func.id == "sum"
    gen, = call.args
    names = tuple(clause.iter.id for clause in gen.generators)
    bindings = {clause.target.id: i for i, clause in enumerate(gen.generators)}
    assert 1 <= len(names) == len(bindings) <= 8
    assert len(set(names) | bindings.keys()) == 2 * len(names)

    def column(node):
        assert isinstance(node, ast.Subscript)
        assert node.slice.value in range(4)
        return ("col", bindings[node.value.id], node.slice.value)

    def tree(node):
        if isinstance(node, ast.Subscript):
            return column(node)
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.UnaryOp):
            assert isinstance(node.op, ast.USub)
            return -node.operand.value
        op = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}[type(node.op)]
        return (op, tree(node.left), tree(node.right))

    comparisons = {
        ast.Eq: ("==", "=="), ast.NotEq: ("!=", "!="),
        ast.Lt: ("<", ">"), ast.LtE: ("<=", ">="),
        ast.Gt: (">", "<"), ast.GtE: (">=", "<="),
    }
    edges = []
    for i, clause in enumerate(gen.generators[1:], 1):
        if not clause.ifs:
            edges.append((0, 0, "*", 0))
            continue
        test, = clause.ifs
        op, = test.ops
        other, = test.comparators
        left, right = column(test.left), column(other)
        parent, child = sorted((left, right), key=lambda col: col[1])
        assert parent[1] < child[1] == i
        operator = comparisons[type(op)][left[1] > right[1]]
        edges.append((parent[1], parent[2], operator, child[2]))
    return (names, tuple(edges), tree(gen.elt)), ast.dump(gen.elt)


def same(actual, expected):
    assert type(actual) is type(expected)
    if isinstance(expected, tuple):
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            same(a, b)
    else:
        assert actual == expected


def formulas():
    # All five binary tree shapes with four leaves, plus precedence alone.
    forms = (
        "(({a}{p}{b}){q}{c}){r}{d}",
        "({a}{p}({b}{q}{c})){r}{d}",
        "({a}{p}{b}){q}({c}{r}{d})",
        "{a}{p}(({b}{q}{c}){r}{d})",
        "{a}{p}({b}{q}({c}{r}{d}))",
        "{a}{p}{b}{q}{c}{r}{d}",
    )
    aliases = ("a9for", "Y", "z_2", "for4", "Item5", "a9for_", "Q7", "tail8")
    tables = ("Main_for", "X12", "source3", "if_4", "Shelf", "FOR", "in7", "L8")
    ops = ("==", "!=", "<", "<=", ">", ">=")
    for k, (style, p, q, r, form) in enumerate(product(range(2), "+-*", "+-*", "+-*", forms)):
        n = 1 + k % 8
        last = aliases[n - 1]
        if style:
            a, b, c, d = "- 0", last + "[3]", "a9for [ 2 ]", "(-1000000)"
        else:
            a, b, c, d = "a9for   [ 0 ]", "-17", last + " [1]", "1000000"
        body = form.format(a=a, b=b, c=c, d=d, p=p, q=q, r=r)
        clauses = ["for  a9for in Main_for"]
        for i in range(1, n):
            row = aliases[i]
            clause = "for " + row + "   in " + tables[i]
            if (k + i) % 5:
                parent = aliases[(k // 3 + 1) % i]
                left = f"{parent} [ {(i + k) % 4} ]"
                right = f"{row}[{(i + 2) % 4}]"
                if (k // 6 + i) % 2:
                    left, right = right, left
                op = ops[(k + i) % 6]
                gap = " " * ((k + i) % 3)
                clause += " if   " + left + gap + op + gap + right
            clauses.append(clause)
        yield "sum  ( " + body + "   " + " ".join(clauses) + "  )"


def boundaries():
    # Missing spaces next to punctuation, names containing keywords and
    # a comparison with an earlier table other than the first.
    for op in ("==", "!=", "<", "<=", ">", ">="):
        for a, b in (("inner[3]", "leaf[1]"), ("leaf[1]", "inner[3]")):
            yield ("sum((leaf[0]--1)for out1 in A for inner in B for leaf in C if "
                   + a + op + b + "for extra in D)")
    yield "sum(0 for row in T)"
    yield "sum(1000000 for record in T)"
    yield "sum(x[0]-x[1] for x in T)"
    yield "sum(item[0] for item in T for other in U)"
    yield "sum(3 for item in T for other in U if item [1] >=other[0])"
    yield "sum( -1 - 2 for a in A )"
    yield "sum( X3 [ 3 ] for X3 in T3 )"
    yield "sum( - 1000000 for digit in Data)"
    yield "sum(3 - - 4 * - 5 - 6 for slot in Pool)"
    yield "sum( x[0] + 0 - x[0] + x[0] * x[0] for x in Data )"
    yield "sum(outerfor [3]for outerfor in innerfor)"
    yield "sum(zfor [1] * zfor [2] - abc2for [1]for zfor in H for abc2for in K)"
    yield "sum( ( - ( 13 ) ) * ( x[0] - - (2) ) for x in Root)"
    yield "sum(" + "(" * 120 + "X[2]" + ")" * 120 + " for X in T)"
    yield "sum(" + "*".join(["(x[0]+y[2])"] * 6) + " for x in P for y in Q)"
    yield "sum(" + "-".join(["x[1]"] * 32) + " for x in T)"
    half = "+".join(f"r[{i % 4}]" for i in range(24))
    wide = f"sum(({half})-({half}) for r in T)"
    yield wide.replace(" for ", " " * (1024 - len(wide)) + " for ")


def main():
    known = "sum((x[1]-y[2])*2 for x in orders for y in lots if y[3] > x[0])"
    same(parse(known), (("orders", "lots"), ((0, 0, "<", 3),),
                        ("*", ("-", ("col", 0, 1), ("col", 1, 2)), 2)))
    same(parse("sum(-1 for a in A for b in B)"),
         (("A", "B"), ((0, 0, "*", 0),), -1))
    shapes = set()
    count = 0
    for source in (*formulas(), *boundaries()):
        assert source.isascii() and len(source) <= 1024
        expected, shape = reference(source)
        shapes.add(shape)
        actual = parse(source)
        assert actual == expected, (source, actual, expected)
        same(actual, expected)
        count += 1
    assert len(shapes) >= 250
    print(count, "AST comparisons,", len(shapes), "distinct arithmetic trees, two hand checks")


if __name__ == "__main__":
    main()
