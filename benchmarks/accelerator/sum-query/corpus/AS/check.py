"""Verify the literal query and compare both bindings on synthetic metadata."""

import ast
import sys
from pathlib import Path
from random import Random

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import SOURCE, direct, specialist


def syntax():
    assert type(SOURCE) is str and SOURCE.splitlines() == [SOURCE] and len(SOURCE) <= 800
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    binding, = [s for s in module.body if isinstance(s, ast.Assign)
                and isinstance(s.targets[0], ast.Name) and s.targets[0].id == "SOURCE"]
    assert isinstance(binding.value, ast.Constant) and binding.value.value == SOURCE
    function, = [s for s in module.body if isinstance(s, ast.FunctionDef) and s.name == "direct"]
    result = function.body[-1]
    statement, = ast.parse(SOURCE).body
    assert isinstance(result, ast.Return) and isinstance(statement, ast.Expr)
    assert ast.dump(result.value) == ast.dump(statement.value)
    query = statement.value
    assert isinstance(query, ast.Call) and not query.keywords
    assert isinstance(query.func, ast.Name) and query.func.id == "sum"
    gen, = query.args
    assert isinstance(gen, ast.GeneratorExp) and len(gen.generators) == 2
    first, second = gen.generators
    assert not first.ifs and len(second.ifs) == 1
    assert (first.iter.id, second.iter.id) == ("sections", "sections2")
    assert first.target.id != second.target.id
    condition, = second.ifs
    assert isinstance(condition, ast.Compare) and len(condition.ops) == 1
    assert isinstance(condition.ops[0], ast.Eq)
    assert (condition.left.slice.value, condition.comparators[0].slice.value) == (2, 2)


def compare(left, right, known=None):
    data = {"sections": left, "sections2": right}
    expected = direct(data)
    result = specialist(data)
    assert type(expected) is type(result) is int
    assert result == expected and result >= 0, (left, right, expected, result)
    if known is not None:
        assert result == known, (known, result)
    assert data == {"sections": left, "sections2": right}
    return result


def examples():
    # Identical IDs never force a match or exclude a pair.
    left = ((7, 2, 1, 10), (7, 2, 1, 10), (7, 9, 1, 25), (0, 1, 3, 99))
    right = ((7, 0, 1, 14), (7, 0, 1, 14), (2, 8, 1, 30), (1, 1, 2, 99))
    # Two 10-line pages contribute 432 each and the 25-line page contributes 267.
    compare(left, right, 1131)
    compare(right, left, 1131)
    compare(left, left, 4 * 15**2)
    compare(right, right, 4 * 16**2)
    compare(left[-1:], right, 0)
    compare(left, (), 0)
    compare((), right, 0)
    compare((), (), 0)
    m = 1_000_000
    compare(((0, 0, -m, m),) * 3, ((0, 0, -m, -m),) * 2, 6 * (2 * m)**2)


def documents(rng, size, common, signed):
    lower = -1_000_000 if signed else 0
    rows = []
    for i in range(size):
        if i and rng.randrange(4) == 0:
            rows.append(rng.choice(rows))
            continue
        doc = rng.choice((0, 1, 1, 9283, rng.randint(lower, 1_000_000)))
        directory = rng.randint(lower, 1_000_000)
        headings = rng.choice((common, 0, 1, 2, rng.randint(lower, 1_000_000)))
        lines = rng.choice((0, lower, 1_000_000, rng.randint(lower, 1_000_000)))
        rows.append((doc, directory, headings, lines))
    rng.shuffle(rows)
    return tuple(rows)


if __name__ == "__main__":
    syntax()
    examples()
    rng = Random(270415)
    for i in range(480):
        signed = i % 3 != 0
        common = rng.randint(-5 if signed else 0, 5)
        left = documents(rng, rng.randrange(13), common, signed)
        right = documents(rng, rng.randrange(13), common, signed)
        result = compare(left, right)
        compare(right, left, result)
        compare(left[::-1], right[::-1], result)
        if i % 5 == 0:
            compare(left + left, right, 2 * result)
            same = compare(left, left)
            copy = tuple(tuple(list(row)) for row in left)
            compare(left, copy, same)
            compare(left, left[::-1], same)
            doubled = left + left
            compare(doubled, doubled, 4 * same)
    print("Passed syntax, hand totals, 480 independent input pairs and self-join checks.")
