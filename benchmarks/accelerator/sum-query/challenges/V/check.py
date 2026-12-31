"""Check four-table syntax and independently counted answers."""

import ast
import builtins
import inspect
import keyword
import sys
from math import prod
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def valid_name(name):
    return (name.isascii() and name.isidentifier() and not name.startswith("_")
            and not keyword.iskeyword(name) and name not in vars(builtins))


def column(expr):
    assert isinstance(expr, ast.Subscript) and isinstance(expr.value, ast.Name)
    assert isinstance(expr.slice, ast.Constant)
    assert type(expr.slice.value) is int and 0 <= expr.slice.value <= 3
    return expr.value.id


def terms(expr, rows):
    if isinstance(expr, ast.BinOp):
        assert isinstance(expr.op, (ast.Add, ast.Sub, ast.Mult))
        left = terms(expr.left, rows)
        right = terms(expr.right, rows)
        return left * right if isinstance(expr.op, ast.Mult) else left + right
    if isinstance(expr, ast.Subscript):
        assert column(expr) in rows
    else:
        if isinstance(expr, ast.UnaryOp):
            assert isinstance(expr.op, ast.USub)
            expr = expr.operand
        assert isinstance(expr, ast.Constant)
        assert type(expr.value) is int and abs(expr.value) <= 1_000_000
    return 1


def depth(node):
    return 1 + max((depth(child) for child in ast.iter_child_nodes(node)), default=0)


def check_query(source, data, direct):
    assert type(source) is str and source.splitlines() == [source] and len(source) <= 800
    statement, = ast.parse(source).body
    assert isinstance(statement, ast.Expr)
    call = statement.value
    assert ast.dump(call) == ast.dump(direct)
    assert isinstance(call, ast.Call) and not call.keywords
    assert isinstance(call.func, ast.Name) and call.func.id == "sum"
    query, = call.args
    assert isinstance(query, ast.GeneratorExp) and len(query.generators) == 4
    rows, tables = [], []
    for step in query.generators:
        assert not step.is_async
        assert isinstance(step.target, ast.Name) and isinstance(step.iter, ast.Name)
        row = step.target.id
        tables.append(step.iter.id)
        if rows:
            relation, = step.ifs
            assert isinstance(relation, ast.Compare)
            op, = relation.ops
            right, = relation.comparators
            assert isinstance(op, (ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE))
            assert {column(relation.left), column(right)} == {rows[-1], row}
        else:
            assert not step.ifs
        rows.append(row)
    assert len(set(rows + tables)) == 8 and all(map(valid_name, rows + tables))
    assert set(tables) == set(data)
    assert sum(1 for _ in ast.walk(query.elt)) <= 64 and depth(query.elt) <= 16
    total = terms(query.elt, rows)
    assert 1 <= total <= 64
    return total


def check_data(data):
    assert type(data) is dict and len(data) == 4
    assert prod(max(1, len(table)) for table in data.values()) <= 2048
    for table in data.values():
        assert type(table) is tuple
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and abs(v) <= 1_000_000 for v in row)


def main():
    samples = list(cases())
    assert len(samples) == 8 and samples == list(cases())
    function = ast.parse(inspect.getsource(cases)).body[0]
    yields = [stmt.value.value for stmt in function.body
              if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Yield)]
    answers = {}
    sources = set()
    counts = {}
    for sample, literal in zip(samples, yields, strict=True):
        assert type(sample) is tuple and isinstance(literal, ast.Tuple)
        label, source, data, answer = sample
        assert type(label) is str and valid_name(label) and label.islower()
        assert label not in answers and source not in sources
        assert type(answer) is int
        label_node, source_node, mapping, direct = literal.elts
        assert isinstance(label_node, ast.Constant) and label_node.value == label
        assert isinstance(source_node, ast.Constant) and source_node.value == source
        assert isinstance(mapping, ast.Dict)
        for key, table in zip(mapping.keys, mapping.values, strict=True):
            assert isinstance(key, ast.Constant) and isinstance(table, ast.Name)
            assert key.value == table.id
        check_data(data)
        counts[label] = check_query(source, data, direct)
        answers[label] = answer
        sources.add(source)

    # Five prefixes reach key 7 with three endings, two reach 8 with two.
    assert answers["ties"] == 5 * 3 + 2 * 2
    # Two adjacent endpoint pairs have three interiors each. The widest
    # pair allows six ordered interiors and has width two.
    assert answers["stairs"] == 2 * 3 + 2 * 6
    # Group by the last two rows for the two peaks of height 2, then 0.
    assert answers["turns"] == (-25 + 11 + 13) + (39 + 33)
    # The two identical middle rows each contribute -7. The other gives 24.
    assert answers["exclusions"] == 2 * (-7) + (36 - 12)
    assert answers["vacant"] == answers["split"] == 0
    # Both first rows square to the same factor. Only one last row qualifies.
    assert answers["wide"] == -2 * (10**30 + 10**6)
    # Removing duplicate copies gives two nonzero middle contributions.
    # A and B contribute 55 or 168, paired with suffix totals of 8 or 20.
    assert counts["expansion"] == 64
    assert answers["expansion"] == 2**3 * (55 * 8 + 168 * 20)
    print("Verified eight four-table chains and all eight hand calculations.")


if __name__ == "__main__":
    main()
