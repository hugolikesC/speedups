"""Small independent checks for the festival flag cutting list."""

import ast
import inspect
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import SOURCE, direct, generate


def check_expression():
    assert type(SOURCE) is str and len(SOURCE) <= 800
    assert SOURCE.isascii() and SOURCE.isprintable()
    statement, = ast.parse(SOURCE).body
    assert isinstance(statement, ast.Expr)
    expression = statement.value
    function = ast.parse(inspect.getsource(direct)).body[0]
    assert isinstance(function.body[-1], ast.Return)
    assert ast.dump(expression) == ast.dump(function.body[-1].value)
    loops = expression.args[0].generators
    assert [loop.iter.id for loop in loops] == ["orders", "designs", "cuts"]
    assert not loops[0].ifs
    for loop in loops[1:]:
        test, = loop.ifs
        assert len(test.ops) == 1 and isinstance(test.ops[0], ast.Eq)


def check_tables(data, n):
    assert type(data) is dict and set(data) == {"orders", "designs", "cuts"}
    for table in data.values():
        assert type(table) is tuple and len(table) == n
        indices = range(n) if n <= 32 else (0, n // 3, n // 2, n - 1)
        for i in indices:
            row = table[i]
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and 0 <= v <= 1000000 for v in row)


def check_sharing(data):
    for a, col, b in (("orders", 0, "designs"), ("designs", 1, "cuts")):
        left = Counter(row[col] for row in data[a])
        right = Counter(row[0] for row in data[b])
        assert left.keys() == right.keys()
        assert any(left[k] > 1 and right[k] > 1 for k in left)


def cutting_list(data):
    # Count flags by style, separating attached flags from loose replacements.
    needed = Counter()
    for design, packs, strings, repeats in data["orders"]:
        for code, style, flags, spares in data["designs"]:
            if code == design:
                needed[style] += packs * spares
                for _ in range(strings):
                    needed[style] += packs * repeats * flags
    total = 0
    for style, copies, width, height in data["cuts"]:
        for _ in range(copies):
            total += needed[style] * width * height
    return total


def main():
    check_expression()
    fixture = {
        "orders": ((7, 2, 3, 4), (7, 1, 2, 1), (9, 1, 1, 1), (10, 2, 1, 1)),
        "designs": ((7, 11, 1, 2), (7, 12, 2, 0), (8, 11, 3, 1), (9, 14, 2, 0)),
        "cuts": ((11, 1, 120, 160), (11, 2, 30, 60),
                 (12, 2, 180, 200), (13, 1, 120, 150)),
    }
    check_tables(fixture, 4)
    assert direct(fixture) == cutting_list(fixture) == 32 * 22800 + 52 * 72000
    for seed in (-7, 0, 1, 29, 987654321):
        for n in (1, 2, 3, 4, 5, 7, 8, 11, 16, 17):
            data = generate(seed, n)
            check_tables(data, n)
            assert data == generate(seed, n)
            if n >= 16:
                check_sharing(data)
            answer = direct(data)
            assert type(answer) is int and answer == cutting_list(data) > 0
    for n in (257, 1024, 8192):
        check_tables(generate(19, n), n)
    print("Checked 50 tiny batches, one hand calculation and three generation sizes.")


if __name__ == "__main__":
    main()
