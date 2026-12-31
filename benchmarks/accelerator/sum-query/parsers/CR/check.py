"""Independent structure checks for the builtins-only comprehension reader."""

def reference(source, ast):
    """Translate Python's parsed tree independently, using loop indices."""
    statement, = ast.parse(source.strip()).body
    query, = statement.value.args
    names = tuple(loop.iter.id for loop in query.generators)
    positions = {g.target.id: i for i, g in enumerate(query.generators)}
    arithmetic = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}
    comparisons = {
        ast.Lt: ("<", ">"), ast.LtE: ("<=", ">="),
        ast.Gt: (">", "<"), ast.GtE: (">=", "<="),
        ast.Eq: ("==", "=="), ast.NotEq: ("!=", "!="),
    }

    def convert(node):
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.UnaryOp):
            assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
            return -node.operand.value
        if isinstance(node, ast.Subscript):
            return "col", positions[node.value.id], node.slice.value
        assert isinstance(node, ast.BinOp)
        return arithmetic[type(node.op)], convert(node.left), convert(node.right)

    edges = []
    directions = set()
    for child, loop in enumerate(query.generators[1:], 1):
        if not loop.ifs:
            edges.append((0, 0, "*", 0))
            continue
        test, = loop.ifs
        op, = test.ops
        right, = test.comparators
        left = convert(test.left)
        right = convert(right)
        flipped = left[1] > right[1]
        directions.add((type(op), flipped))
        if flipped:
            left, right = right, left
        assert left[1] < child == right[1]
        edges.append((left[1], left[2], comparisons[type(op)][flipped], right[2]))

    result = names, tuple(edges), convert(query.elt)
    return result, ast.dump(query.elt), directions


def fixtures():
    # The closing subscript or parenthesis may touch the following keyword.
    yield "sum(0 for x in T)"
    yield "  sum  ( - 0 for x in T )  "
    yield "sum(-1000000 for x in T for y in U)"
    yield "sum( 1000000 - - 9 - 0 for item in pack )"
    yield "sum(3*4*5-6+7-8*9 for a in T)"
    yield "sum(- ( ( 4 ) ) + 3 * (5 - -1) for x in X)"
    yield "sum((Q[2] * (Q[2] - - 5))for Q in Rows)"
    yield "sum((a[1] - b[2]) * 2 for a in orders for b in lots if b[3] > a[0])"
    yield "sum( x4for [ 0 ]for x4for in Afor for b in B if x4for [ 2 ]!=b[0]for c in C)"
    yield "sum((a[0]+b[1])*(a[2]-b[3])for a in A for b in B if b[0]==a[1])"
    yield "sum(a[0] - (b[1] - (c[0] - d[3])) for a in A for b in B for c in C for d in D)"
    yield "sum(" + " - ".join(str(i) for i in range(32)) + " for u in rows)"
    batch = "(" + "+".join(["x[0]"] * 12) + ")"
    yield "sum(" + "+".join([batch] * 4) + " for x in rows)"
    yield "sum(" + "*".join(["(x[1]-x[2])"] * 6) + " for x in rows)"
    yield "sum(" + "(" * 145 + "0 * - 23 + 17" + ")" * 145 + "for a in T)"
    short = "sum(x[3] for x in Samples)"
    yield short.replace("[", "[" + " " * (1024 - len(short)))

    # These are parser inputs only. Each pass varies a numeric leaf so the
    # number of different arithmetic syntax trees is independent of spacing.
    rows = ("xfor", "if2", "Ab_4", "z", "r2for", "inside", "V_", "t99")
    tables = ("offer", "inbox", "ABC", "z9", "Salesfor", "C2", "v_", "tt")
    relations = ("==", "!=", "<", ">", "<=", ">=")
    for i in range(384):
        width = 1 + i % 8
        a = f"{rows[width - 1]}[{i % 4}]"
        b = f"{rows[(i // 5) % width]}[{(i + 1) % 4}]"
        c = f"{rows[0]}[{(i + 2) % 4}]"
        k = i + 11
        formula = (
            f"{a} - {b} - {k} * {c}",
            f"({a}+{b})*({k}-{c})",
            f"{a}*{b}*{c}*-{k}",
            f"(({k}-{a})-({b}-{c}))",
            f"0*{a}+{k}*({c}-{c})",
            f"- {k} + ( {c} - {a} * ({b} + 1) )",
            f"{k} - -3 * {b} + {a} - {c}",
            f"{b}*({a}+({c}*-{k}))",
        )[(i // 8) % 8]
        clauses = []
        for child in range(width):
            clause = f"for {rows[child]} in {tables[child]}"
            j = i // 8 + child
            if child and j % 5:
                parent = (j // 2) % child
                left = f"{rows[parent]}[{j % 4}]"
                right = f"{rows[child]}[{(j + 3) % 4}]"
                if (j // 6) % 2:
                    left, right = right, left
                clause += f" if {left}{relations[j % 6]}{right}"
            clauses.append(clause)
        text = "sum(" + formula + " " + " ".join(clauses) + ")"
        if i % 3 == 1:
            text = text.replace("[", " [ ").replace("]", " ] ").replace(" ", "  ")
        elif i % 3 == 2:
            text = text.replace("] for", "]for").replace(") for", ")for")
        yield text


def exact_types(value):
    if type(value) is tuple:
        return all(exact_types(x) for x in value)
    return type(value) is int or type(value) is str


def main():
    # Only sys, already present in a clean interpreter, precedes the reader.
    import sys
    sys.path.insert(0, __file__.removesuffix("check.py"))
    before = set(sys.modules)
    from reader import parse
    first = parse("sum((x[1]-y[2])*2 for x in orders for y in lots if y[3] > x[0])")
    assert first == (
        ("orders", "lots"),
        ((0, 0, "<", 3),),
        ("*", ("-", ("col", 0, 1), ("col", 1, 2)), 2),
    )
    assert set(sys.modules) - before <= {"reader"}

    import ast
    trees, directions, widths = set(), set(), set()
    for source in fixtures():
        assert source.isascii() and len(source) <= 1024
        expected, tree, orientations = reference(source, ast)
        result = parse(source)
        assert exact_types(result) and result == expected, (source, expected, result)
        trees.add(tree)
        directions.update(orientations)
        widths.add(len(result[0]))
    assert len(trees) == 400
    assert widths == set(range(1, 9))
    assert directions == {
        (op, flipped) for op in (ast.Eq, ast.NotEq, ast.Lt, ast.Gt, ast.LtE, ast.GtE)
        for flipped in (False, True)
    }


if __name__ == "__main__":
    main()
