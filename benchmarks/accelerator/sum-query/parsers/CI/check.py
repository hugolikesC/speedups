"""Compare the reader with Python's syntax tree, without running queries."""

import ast
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reader import parse


def reference(source):
    tree = ast.parse(source.strip())
    call = tree.body[0].value
    assert call.func.id == "sum" and len(call.args) == 1
    comp = call.args[0]
    loops = comp.generators
    rows = {clause.target.id: i for i, clause in enumerate(loops)}
    names = tuple(clause.iter.id for clause in loops)
    ops = {ast.Eq: ("==", "=="), ast.NotEq: ("!=", "!="),
           ast.Lt: ("<", ">"), ast.LtE: ("<=", ">="),
           ast.Gt: (">", "<"), ast.GtE: (">=", "<=")}
    directions = set()
    edges = []
    for child, clause in enumerate(loops[1:], 1):
        if not clause.ifs:
            edges.append((0, 0, "*", 0))
            continue
        predicate, = clause.ifs
        left, right = predicate.left, predicate.comparators[0]
        flipped = rows[left.value.id] == child
        if flipped:
            left, right = right, left
        parent = rows[left.value.id]
        assert parent < child == rows[right.value.id]
        pair = ops[type(predicate.ops[0])]
        directions.add((pair[0], flipped))
        edges.append((parent, left.slice.value, pair[flipped], right.slice.value))

    def visit(node):
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.UnaryOp):
            assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
            return -node.operand.value
        if isinstance(node, ast.Subscript):
            return "col", rows[node.value.id], node.slice.value
        op = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}[type(node.op)]
        return op, visit(node.left), visit(node.right)

    return (names, tuple(edges), visit(comp.elt)), directions, ast.dump(comp.elt)


def inspect_output(expr, count):
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, a, b = expr
    assert type(op) is str
    if op == "col":
        assert type(a) is int and 0 <= a < count
        assert type(b) is int and 0 <= b < 4
        return 1, 1, 1
    assert op in ("+", "-", "*")
    n1, d1, t1 = inspect_output(a, count)
    n2, d2, t2 = inspect_output(b, count)
    return n1 + n2 + 1, 1 + max(d1, d2), t1 * t2 if op == "*" else t1 + t2


def verify(source, known=None):
    assert source.isascii() and len(source) <= 1024
    expected, directions, shape = reference(source)
    result = parse(source)
    assert type(result) is tuple and result == expected, (source, expected, result)
    if known is not None:
        assert result == known
    names, edges, expr = result
    assert type(names) is tuple and 1 <= len(names) <= 8
    assert all(type(name) is str for name in names)
    assert type(edges) is tuple and len(edges) + 1 == len(names)
    for edge in edges:
        assert type(edge) is tuple and tuple(map(type, edge)) == (int, int, str, int)
    nodes, depth, terms = inspect_output(expr, len(names))
    assert nodes <= 95 and depth <= 32 and terms <= 64
    return directions, shape


def boundaries():
    verify("sum((x[1]-y[2])*2 for x in orders for y in lots if y[3] > x[0])",
           (("orders", "lots"), ((0, 0, "<", 3),),
            ("*", ("-", ("col", 0, 1), ("col", 1, 2)), 2)))
    verify(" sum  ( buyfor [ 2 ]for   buyfor   in   checkin  ) ",
           (("checkin",), (), ("col", 0, 2)))
    verify("sum(- 0 for x in a for z in b)", (("a", "b"), ((0, 0, "*", 0),), 0))
    verify("sum(7-3-2*4*5 for n in ns)",
           (("ns",), (), ("-", ("-", 7, 3), ("*", ("*", 2, 4), 5))))
    verify("sum(0 * (n[0] + 0) - -1000000 for n in ns)")
    verify("sum(- ( ( 1000000 ) )for var in vals)")
    verify("sum((x[0]+-3)*((x[1]-x[2])*(4+x[3])) for x in R)")
    verify("sum(sum[0]for sum in Table for total in Counts if sum[3]!=total[1])")
    verify("sum(8-x[0]*(-2*(x[1]+x[3]))*4-9 for x in First)")
    verify("sum(a[0]+forage[1]for a in A for in2 in B if in2[3]<=a[0]for "
           "forage in C if in2[0]!=forage[3]for last in D)")
    verify("sum(" + "(" * 170 + "r[1]" + ")" * 170 + "for r in T)")
    verify(("sum(r[0]" + " - 1" * 31 + " for r in T)").ljust(1024))
    verify("sum(" + "*".join(["(r[0]+r[1])"] * 6) + " for r in T)")
    factors = ["r[3]"] * 48
    while len(factors) > 1:
        factors = [f"({factors[i]}*{factors[i+1]})" if i + 1 < len(factors) else factors[i]
                   for i in range(0, len(factors), 2)]
    verify("sum(" + factors[0] + " for r in T)")


def varied():
    aliases = ("a2for", "info", "forage", "before", "row_4", "X5", "spin", "end_")
    names = ("Table_in", "ifRows", "Cost3", "xfor", "one", "For", "in2", "Ledger")
    symbols = ("==", "!=", "<", ">", "<=", ">=")
    observed, formulas = set(), set()
    for i in range(480):
        length = 1 + i % 8
        space = " " * (1 + i % 4)
        pad = " " * (i % 3)

        def field(j, k):
            return aliases[j] + pad + "[" + pad + str(k % 4) + pad + "]"

        x, y, z = field(0, i), field(length - 1, i + 2), field(i // 3 % length, i + 1)
        number = str(13 * i + 1)
        expression = (
            f"{x}-{y}-{z}*{number}",
            f"(({x}+{number})*({y}-{z}))",
            f"-{space}{number}+{x}*({z}+{y})",
            f"{x}--{number}*{y}-{z}",
            f"({number} + {x} * {y} * {z})",
            f"{x}*({y}-({z}+-{number}))",
            f"(({x} - {y}) + ({number} * ({z}-{x})))",
            f"(({x}+{y})*({z} + {x})*({number} - {y}))",
        )[(i // 8) % 8]
        source = "sum" + pad + "(" + pad + expression
        for j in range(length):
            gap = "" if source.endswith(("]", ")")) and (i + j) % 2 else space
            source += gap + "for" + space + aliases[j] + space + "in" + space + names[j]
            if j and (i + j) % 7:
                a = field((i // 2) % j, i + j)
                b = field(j, i - j)
                if (i // 6 + j) % 2:
                    a, b = b, a
                source += space + "if" + space + a + pad + symbols[(i + j) % 6] + pad + b
        directions, shape = verify(source + pad + ")")
        observed.update(directions)
        formulas.add(shape)
    assert observed == {(op, flip) for op in symbols for flip in (True, False)}
    assert len(formulas) == 480


if __name__ == "__main__":
    boundaries()
    varied()
    print("Boundary cases and 480 distinct formulas passed in both comparison directions")
