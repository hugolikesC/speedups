"""Compare the small reader with Python syntax trees without evaluating input."""

import ast
from itertools import product
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reader import parse


class SignedLiterals(ast.NodeTransformer):
    """The contract represents a negative literal as one signed integer."""

    def visit_UnaryOp(self, node):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        return ast.Constant(value=-node.operand.value)


def as_tree(expr, rows):
    """Reconstruct the arithmetic syntax for a structural comparison."""
    if type(expr) is int:
        assert -1_000_000 <= expr <= 1_000_000
        return ast.Constant(value=expr), 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, a, b = expr
    assert type(op) is str
    if op == "col":
        assert type(a) is int and 0 <= a < len(rows)
        assert type(b) is int and 0 <= b < 4
        base = ast.Name(id=rows[a], ctx=ast.Load())
        field = ast.Subscript(value=base, slice=ast.Constant(value=b), ctx=ast.Load())
        return field, 1, 1, 1
    left, ln, ld, lt = as_tree(a, rows)
    right, rn, rd, rt = as_tree(b, rows)
    kind = {"+": ast.Add, "-": ast.Sub, "*": ast.Mult}[op]
    tree = ast.BinOp(left=left, op=kind(), right=right)
    width = lt * rt if op == "*" else lt + rt
    return tree, ln + rn + 1, max(ld, rd) + 1, width


def reference_edges(loops, rows):
    # Each pair gives the parent-first spelling for either operand order.
    spellings = {ast.Lt: ("<", ">"), ast.Gt: (">", "<"),
                 ast.LtE: ("<=", ">="), ast.GtE: (">=", "<="),
                 ast.Eq: ("==", "=="), ast.NotEq: ("!=", "!=")}
    edges = []
    for child, loop in enumerate(loops[1:], 1):
        if not loop.ifs:
            edges.append((0, 0, "*", 0))
            continue
        test, = loop.ifs
        comp, = test.ops
        rhs, = test.comparators
        fields = [(rows.index(node.value.id), node.slice.value) for node in (test.left, rhs)]
        flipped = fields[1][0] < fields[0][0]
        (p, a), (i, b) = sorted(fields)
        assert p < i == child
        edges.append((p, a, spellings[type(comp)][flipped], b))
    return tuple(edges)


def check(source):
    assert source.isascii() and len(source) <= 1024
    stmt, = ast.parse(source.strip(" ")).body
    query, = stmt.value.args
    rows = tuple(loop.target.id for loop in query.generators)
    tables = tuple(loop.iter.id for loop in query.generators)
    assert 1 <= len(rows) <= 8 and len(set(rows + tables)) == 2 * len(rows)
    answer = parse(source)
    assert type(answer) is tuple and len(answer) == 3
    names, edges, expr = answer
    assert type(names) is tuple and all(type(n) is str for n in names)
    assert names == tables, (source, names, tables)
    assert type(edges) is tuple and edges == reference_edges(query.generators, rows), source
    for edge in edges:
        assert type(edge) is tuple and tuple(map(type, edge)) == (int, int, str, int)
    observed, nodes, depth, terms = as_tree(expr, rows)
    assert nodes <= 95 and depth <= 32 and terms <= 64
    expected = SignedLiterals().visit(query.elt)
    shape = ast.dump(expected)
    assert ast.dump(observed) == shape, (source, expr, shape)
    return shape


def comparisons():
    for op, reverse in (("==", "=="), ("!=", "!="), ("<", ">"),
                        (">", "<"), ("<=", ">="), (">=", "<=")):
        prefix = "sum(x[1]-2*z[3]for x in X for y in Y for z in Z if "
        for test, normalized in (("y [ 2 ] " + op + " z [0]", op),
                                 ("z[0]" + op + "y[2]", reverse)):
            source = prefix + test + ")"
            check(source)
            assert parse(source) == (
                ("X", "Y", "Z"), ((0, 0, "*", 0), (1, 2, normalized, 0)),
                ("-", ("col", 0, 1), ("*", 2, ("col", 2, 3))),
            )


def all_parents():
    for child in range(1, 8):
        for parent in range(child):
            earlier, later = f"v{parent}[3]", f"v{child}[1]"
            expected = [(0, 0, "*", 0)] * 7
            expected[child - 1] = (parent, 3, "<=", 1)
            for guard in (earlier + "<=" + later, later + ">=" + earlier):
                clauses = [f"for v{i} in T_{i}" for i in range(8)]
                clauses[child] += " if " + guard
                source = "sum(" + later + "-" + earlier + " " + " ".join(clauses) + ")"
                check(source)
                assert parse(source)[1] == tuple(expected)


def spaced(tokens, rng):
    # Insert spaces only at token boundaries. Neighbouring words need one.
    text = []
    previous = ""
    for token in tokens:
        if previous:
            minimum = int((previous[-1].isalnum() or previous[-1] == "_")
                          and token[0].isalnum())
            text.append(" " * (minimum + rng.randrange(3)))
        text.append(token)
        previous = token
    return "".join(text)


def varied():
    rng = Random(8264)
    identifiers = ("before", "inlet", "if2", "x_in", "A0", "r", "row_", "Z")
    sources = ("forSale", "orders", "info", "ifNeeded", "next_", "Q", "ab_in_cd", "R9")

    def field(row):
        return [row, "[", str(rng.randrange(4)), "]"]

    def subtree(level, rows):
        if level == 0 or rng.randrange(7) == 0:
            if rng.randrange(3):
                return field(rng.choice(rows))
            return rng.choice(([], ["-"])) + [str(rng.choice((0, 1, 8, 37, 1_000_000)))]
        left, right = subtree(level - 1, rows), subtree(level - 1, rows)
        body = left + [rng.choice(("+", "-", "*"))] + right
        return ["("] + body + [")"] if rng.randrange(2) else body

    for i in range(384):
        rows = identifiers[:1 + i % 8]
        formula = subtree(3, rows) + [rng.choice(("+", "-", "*")), str(1000 + i)]
        tokens = ["sum", "("] + formula
        for j, row in enumerate(rows):
            tokens += ["for", row, "in", sources[j]]
            if j and rng.randrange(4):
                prior = rows[rng.randrange(j)]
                lhs, rhs = (row, prior) if rng.randrange(2) else (prior, row)
                op = rng.choice(("==", "!=", "<", "<=", ">", ">="))
                tokens += ["if"] + field(lhs) + [op] + field(rhs)
        yield spaced(tokens + [")"], rng)


def limits():
    for source in (
        "sum(0 for a in A)",
        "sum(- 0 for a in A)",
        "sum(- 1000000 for x in X)",
        "sum(1000000 - -1000000 for k in K)",
        "sum(i[2]*-1--2+-0 for i in items)",
        "sum(0*0-0+0*-0 for z in Z)",
        "sum((x[1]-y[2])*2 for x in orders for y in lots if y[3] > x[0])",
        "sum ( ( before [ 2 ] - - 32 ) * 7 for before in before_ )  ",
        "sum((A[1] - (A[0]-A[2]))for A in A1 for B in B1 if A[2]>=B[3]for C in C1)",
        "sum(in2[0]+ifz[3] for in2 in x_in for ifz in tablefor if ifz[1] != in2[3])",
        "sum((Q[0]+Q[1])*(Q[2]-Q[3])*(Q[0]+1)for Q in QQ)",
        "sum(sum[0] for sum in data)",
        "sum(h[3]for a in A for b in B for c in C for d in D for e in E "
        "for f in F for g in G for h in H)",
    ):
        check(source)

    for signs in product("+-*", repeat=3):
        a, b, c = signs
        check(f"sum(x[0]{a}x[1]{b}x[2]{c}x[3]for x in X)")
        check(f"sum(x[0]{a}(x[1]{b}x[2]){c}x[3]for x in X)")

    # The node, depth, distribution and line bounds are attained separately.
    parts = [f"row[{i % 4}]" for i in range(48)]
    while len(parts) > 1:
        parts = [f"({a}*{b})" for a, b in zip(parts[::2], parts[1::2])] + (
            parts[-1:] if len(parts) % 2 else [])
    check("sum(" + parts[0] + " for row in items)")
    check("sum(" + "-".join(["r[0]"] * 32) + " for r in R)")
    check("sum(" + "*".join(["(a[1]-1)"] * 6) + " for a in A)")
    check("sum(" + "(" * 96 + "y[0]" + ")" * 96 + " for y in Y)")
    long_row = "if_" + "in_" * 145 + "for"
    check(f"sum({long_row} [ 2 ]for {long_row}    in    for_in_if)")
    source = "sum(alpha[2] for alpha in labels)"
    check(source.replace("[", " " * (1024 - len(source)) + "["))


def main():
    comparisons()
    all_parents()
    limits()
    structures = {check(source) for source in varied()}
    assert len(structures) == 384
    print("Passed 384 distinct seeded formulas plus precedence, orientation and limit checks.")


if __name__ == "__main__":
    main()
