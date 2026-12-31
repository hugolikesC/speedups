"""Cross-check normalized query trees against Python syntax without execution."""

import ast
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reader import parse


def reference(source, orientations):
    stmt, = ast.parse(source.strip()).body
    call = stmt.value
    assert call.func.id == "sum" and not call.keywords
    query, = call.args
    clauses = query.generators
    names = tuple(c.iter.id for c in clauses)
    rows = {c.target.id: i for i, c in enumerate(clauses)}

    def column(node):
        assert isinstance(node, ast.Subscript)
        return rows[node.value.id], node.slice.value

    comparisons = {
        "Lt()": ("<", ">"), "LtE()": ("<=", ">="),
        "Gt()": (">", "<"), "GtE()": (">=", "<="),
        "Eq()": ("==", "=="), "NotEq()": ("!=", "!="),
    }
    edges = []
    for child, clause in enumerate(clauses[1:], 1):
        if not clause.ifs:
            edges.append((0, 0, "*", 0))
            continue
        test, = clause.ifs
        op, = test.ops
        rhs, = test.comparators
        left = column(test.left)
        right = column(rhs)
        assert max(left[0], right[0]) == child and left[0] != right[0]
        parent, new = sorted((left, right))
        forward, backward = comparisons[ast.dump(op)]
        orientations.add((forward, left == new))
        edges.append((parent[0], parent[1], backward if left == new else forward, new[1]))

    arithmetic = {"Add()": "+", "Sub()": "-", "Mult()": "*"}

    def convert(node):
        if isinstance(node, ast.Subscript):
            return "col", *column(node)
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.UnaryOp):
            assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
            return -node.operand.value
        return arithmetic[ast.dump(node.op)], convert(node.left), convert(node.right)

    return names, tuple(edges), convert(query.elt)


def validate_tree(tree, width):
    if type(tree) is int:
        assert -1000000 <= tree <= 1000000
        return 1, 1, 1
    assert type(tree) is tuple and len(tree) == 3
    op, a, b = tree
    assert type(op) is str
    if op == "col":
        assert type(a) is int and 0 <= a < width
        assert type(b) is int and 0 <= b < 4
        return 1, 1, 1
    assert op in ("+", "-", "*")
    ln, ld, lt = validate_tree(a, width)
    rn, rd, rt = validate_tree(b, width)
    return ln + rn + 1, 1 + max(ld, rd), lt * rt if op == "*" else lt + rt


def fixed():
    yield "sum(0 for r in T)"
    yield "  sum  ( - 0 for r   in    Zero  )   "
    yield "sum(1000000*-1000000+z[0]--42 for z in Q)"
    yield "sum((-9)-4-3*2*1+0 for x in Numbers)"
    yield "sum(a[1]-(a[2]-a[3]) for a in A)"
    yield "sum(b[1]*0+b[1]-b[1] for b in Items)"
    yield "sum(a[0]*(a[1]*a[2]) for a in A)"
    yield "sum((x[1]-y[2])*2 for x in orders for y in lots if y[3] > x[0])"
    yield "sum(therefor [ 0 ]for therefor   in   Tin for inB in forT if inB[0]!=therefor[1])"
    yield "sum((2)for r in R for s in S if s[1]<r[0]for t in T if r[2]>=t[3])"
    yield "sum( - 8 * ( - 1 + ( - 2 ) ) for x in Rows for y in Values for z in Others)"
    yield "sum(" + "(" * 140 + "z[3]" + ")" * 140 + " for z in Deep)"
    yield "sum(" + "*".join(["(r[0]-r[1])"] * 6) + " for r in Terms)"
    half = "+".join(["t[2]"] * 24)
    yield "sum(" + half + "+(" + half + ") for t in Nodes)"
    yield "sum(" + "-".join(str(i) for i in range(32)) + " for x in Depth)"
    long_name = "A" + "a_0" * 150
    line = "sum(" + long_name + "[2] for " + long_name + " in Wide)"
    yield line.replace("(", "(" + " " * (1024 - len(line)), 1)


def spacing():
    """Vary each side of every operator independently in both orientations."""
    for index, op in enumerate(("==", "!=", "<", "<=", ">", ">=")):
        for reverse in (False, True):
            a, b = "prefix_for [ 2 ]", "if2[ 0 ]"
            if reverse:
                a, b = b, a
            for mask in range(4):
                left_gap = "  " if mask & 1 else ""
                right_gap = "   " if mask & 2 else ""
                condition = a + left_gap + op + right_gap + b
                number = 20000 + 8 * index + 4 * reverse + mask
                yield (f"sum(prefix_for[3]- -{number} for prefix_for in Table1 "
                       f"for if2 in Table2 if {condition}for x in Extra)")


def varied():
    """Create only query data, with different spacing, grouping and clause shapes."""
    rng = Random(41703)
    names = ("beforefor", "X", "x", "in_2", "ifA", "z3", "Y_", "After")
    tables = ("Tfor", "Box", "Tin", "M_9", "T5", "IF", "S6", "sets")
    comparisons = ("==", "!=", "<", "<=", ">", ">=")

    def field(row):
        return [row, "[", str(rng.randrange(4)), "]"]

    def spaced(tokens):
        pieces = [" " * rng.randrange(3)]
        previous = ""
        for token in tokens:
            gap = rng.randrange(3)
            if previous and (previous[-1].isalnum() or previous[-1] == "_") and token[0].isalpha():
                gap = max(gap, 1)
            pieces.extend((" " * gap, token))
            previous = token
        return "".join(pieces) + " " * rng.randrange(3)

    for i in range(384):
        width = 1 + i % 8
        # A unique literal makes every arithmetic tree distinct.
        atoms = [[str(10000 + i)]]
        for _ in range(rng.randint(1, 6)):
            if rng.randrange(4):
                atoms.append(field(names[rng.randrange(width)]))
            else:
                atoms.append(["-", str(rng.randrange(500))])
        rng.shuffle(atoms)
        while len(atoms) > 1:
            k = rng.randrange(len(atoms) - 1)
            combined = atoms[k] + [rng.choice(("+", "-", "*"))] + atoms[k + 1]
            if rng.randrange(2):
                combined = ["("] + combined + [")"]
            atoms[k:k + 2] = [combined]
        tokens = ["sum", "("] + atoms[0]
        for child in range(width):
            tokens.extend(("for", names[child], "in", tables[child]))
            mode = (i // 8 + child) % 13
            if child and mode != 12:
                a = field(names[rng.randrange(child)])
                b = field(names[child])
                if mode >= 6:
                    a, b = b, a
                tokens += ["if"] + a + [comparisons[mode % 6]] + b
        yield spaced(tokens + [")"])


def main():
    hand = "sum((a[3]--2)*b[0]+a[1]-a[1] for a in A for b in B if b[1]>=a[2] for c in C for d in D if b[0]!=d[3])"
    assert parse(hand) == (
        ("A", "B", "C", "D"),
        ((0, 2, "<=", 1), (0, 0, "*", 0), (1, 0, "!=", 3)),
        ("-", ("+", ("*", ("-", ("col", 0, 3), -2), ("col", 1, 0)),
               ("col", 0, 1)), ("col", 0, 1)),
    )
    orientations = set()
    trees = set()
    maxima = [0, 0, 0]
    examples = [hand, *fixed(), *spacing(), *varied()]
    for source in examples:
        assert source.isascii() and len(source) <= 1024
        expected = reference(source, orientations)
        actual = parse(source)
        assert actual == expected, (source, expected, actual)
        assert type(actual) is tuple
        names, edges, tree = actual
        assert type(names) is tuple and all(type(t) is str for t in names)
        assert type(edges) is tuple and len(edges) == len(names) - 1
        for edge in edges:
            assert type(edge) is tuple and tuple(map(type, edge)) == (int, int, str, int)
        counts = validate_tree(tree, len(names))
        maxima = [max(x, y) for x, y in zip(maxima, counts)]
        trees.add(tree)
    assert maxima == [95, 32, 64]
    assert len(trees) >= 432
    assert orientations == {(op, left) for op in ("==", "!=", "<", "<=", ">", ">=")
                            for left in (False, True)}
    print(len(examples), "queries and", len(trees), "distinct expression trees passed.")


if __name__ == "__main__":
    main()
