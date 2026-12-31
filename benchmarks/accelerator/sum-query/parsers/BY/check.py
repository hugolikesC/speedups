"""Compare a byte cursor with Python's syntax trees on valid query text."""

import ast
import sys
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reader import parse


def reference(source):
    statement, = ast.parse(source.strip(" ")).body
    query, = statement.value.args
    names = tuple(loop.iter.id for loop in query.generators)
    rows = {loop.target.id: i for i, loop in enumerate(query.generators)}
    comparisons = {
        ast.Eq: ("==", "=="), ast.NotEq: ("!=", "!="),
        ast.Lt: ("<", ">"), ast.Gt: (">", "<"),
        ast.LtE: ("<=", ">="), ast.GtE: (">=", "<="),
    }
    arithmetic = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}

    def field(node):
        return rows[node.value.id], node.slice.value

    def read(node):
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.UnaryOp):
            assert isinstance(node.op, ast.USub)
            return -node.operand.value
        if isinstance(node, ast.Subscript):
            return ("col", *field(node))
        return arithmetic[type(node.op)], read(node.left), read(node.right)

    edges = []
    for i, loop in enumerate(query.generators[1:], 1):
        if not loop.ifs:
            edges.append((0, 0, "*", 0))
            continue
        test, = loop.ifs
        lhs, rhs = field(test.left), field(test.comparators[0])
        sign = comparisons[type(test.ops[0])][lhs[0] == i]
        (parent, a), (child, b) = sorted((lhs, rhs))
        assert parent < child == i
        edges.append((parent, a, sign, b))
    return (names, tuple(edges), read(query.elt)), ast.dump(query.elt)


def same(actual, expected):
    assert type(actual) is type(expected) and actual == expected, (actual, expected)
    if isinstance(expected, tuple):
        for x, y in zip(actual, expected):
            same(x, y)


def samples():
    # Vary all three arithmetic operators independently of comparison direction.
    ops = ("==", "!=", "<", "<=", ">", ">=")
    combinations = product("+-*", "+-*", "+-*", ops, (False, True))
    for i, (a, b, c, op, reverse) in enumerate(combinations):
        gap = ("", " ", "   ")[i % 3]
        sep = " " * (1 + i % 4)
        u = gap.join(("Ffor", "[", str(i % 4), "]"))
        v = gap.join(("in9", "[", str((i // 2) % 4), "]"))
        w = gap.join(("if_2", "[", str((i // 5) % 4), "]"))
        number = "-" + gap + str(i + 1)
        layouts = (
            (u, a, v, b, number, c, w),
            ("(", u, a, v, ")", b, "(", number, c, w, ")"),
            (u, a, "(", v, b, "(", number, c, w, ")", ")"),
            ("(", "(", u, a, number, ")", b, v, ")", c, w),
        )
        body = gap.join(layouts[i % len(layouts)])
        first = sep.join(("for", "Ffor", "in", "Tfor"))
        second = sep.join(("for", "in9", "in", "inside"))
        third = sep.join(("for", "if_2", "in", "A_8", "if"))
        if i % 5:
            second += sep + "if" + sep + v + gap + "!=" + gap + u + gap
        else:
            second += sep
        parent = u if i % 7 < 3 else v
        comparison = (w, op, parent) if reverse else (parent, op, w)
        yield (gap + "sum" + gap + "(" + gap + body + gap + first + sep
               + second + third + sep + gap.join(comparison) + gap + ")" + gap)


def boundaries():
    yield "sum(-   0 for f in T)"
    yield "sum(1000000 for a in A)"
    yield "sum(-1000000 for F in ff)"
    yield "sum(7-2-3-1 for iterator in Stocks)"
    yield "sum(0-(8-2*(0+3))-4*0*9 for it in Stock)"
    yield "sum(- 17 * (- 123 + b[1] * 2) for b in Stock)"
    yield "sum(0*0-0+0*(0-0) for y in Tall)"
    yield "sum(x[0]--1*(-2--3)for x in X)"
    yield "sum(((- 1))for row7 in T_in_7   for new in table_for)"
    yield "sum(   f [ 3 ]   for    f    in    formless  )".ljust(1024)
    row = "for_in_if" * 54
    long_line = "sum(" + row + "[2]for " + row + " in supplies)"
    yield long_line.rjust(1024)
    yield "sum(" + "(" * 120 + "x[1]" + ")" * 120 + "for x in T)"
    yield "sum(" + "*".join(["x[1]"] * 32) + " for x in A)"
    yield "sum(" + "*".join(["(x[0]-y[1])"] * 6) + " for x in A for y in B)"
    # 48 leaves and 47 binary operations.
    body = "+".join(["(x[0]*y[1]-2)"] * 16)
    yield "sum(" + body + " for x in X for y in Y)"
    yield (
        "sum(((r7[0]-r6[1])*r4[2]+r3[3])*r0[2]-r5[3] for r0 in T0 "
        "for r1 in T1 if r1[0]==r0[1]for r2 in T2 "
        "for r3 in T3 if r0[2]<=r3[3]for r4 in T4 if r4[3]>r2[2] "
        "for r5 in T5 if r5[0]!=r3[1]for r6 in T6 "
        "for r7 in T7 if r6[1]<r7[2])"
    )


def main():
    example = "sum((x[1]-y[2])*2 for x in orders for y in lots if y[3] > x[0])"
    known = (("orders", "lots"), ((0, 0, "<", 3),),
             ("*", ("-", ("col", 0, 1), ("col", 1, 2)), 2))
    same(parse(example), known)
    trees = set()
    for source in (*samples(), *boundaries(), example):
        assert source.isascii() and len(source) <= 1024
        expected, tree = reference(source)
        same(parse(source), expected)
        trees.add(tree)
    assert len(trees) >= 325
    same(parse(example), known)
    print("Distinct formula trees checked", len(trees))


if __name__ == "__main__":
    main()
