"""Verify the source, the literal query and the grouped reference."""

import ast
import sys
from pathlib import Path
from random import Random

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from workload import SOURCE, direct, specialist


def check_source():
    assert SOURCE.isascii() and len(SOURCE) <= 800
    assert "\n" not in SOURCE and "\r" not in SOURCE
    statement, = ast.parse(SOURCE).body
    assert isinstance(statement, ast.Expr)
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    function, = (s for s in module.body if isinstance(s, ast.FunctionDef) and s.name == "direct")
    result, = (s.value for s in function.body if isinstance(s, ast.Return))
    assert ast.dump(statement.value) == ast.dump(result)
    generator, = result.args
    assert [g.iter.id for g in generator.generators] == ["traffic", "traffic2"]


def compare(first, second, hand=None):
    data = {"traffic": first, "traffic2": second}
    expected = direct(data)
    result = specialist(data)
    assert type(result) is type(expected) is int
    assert result == expected, (data, result, expected)
    if hand is not None:
        assert result == hand
    assert data["traffic"] is first and data["traffic2"] is second


def make_table(rng, size, signed):
    bound = 1_000_000
    low = -bound if signed else 0
    labels = (0, 1, 19, 8731, bound, low)
    values = (low, 0, 1, 3, 27, bound)
    rows = []
    for _ in range(size):
        if rows and rng.randrange(4) == 0:
            rows.append(rng.choice(rows))
        else:
            directory = rng.choice(labels) if rng.randrange(5) else rng.randint(low, bound)
            document = rng.choice(labels)
            outgoing = rng.randint(low, bound)
            incoming = rng.choice(values) if rng.randrange(2) else rng.randint(low, bound)
            rows.append((directory, document, outgoing, incoming))
    rng.shuffle(rows)
    return tuple(rows)


def main():
    check_source()
    first = ((9, 101, 7, 2), (9, 102, 0, 3), (27, 103, 1, 4))
    second = ((27, 103, 1, 4), (9, 102, 0, 3), (9, 101, 7, 2))
    compare(first, second, 5 * 5 + 4 * 4)
    compare(first, first, 41)
    duplicate = ((9, 999, 7, 7), (9, 999, 7, 7), (2, 0, 1, 13))
    compare(first, duplicate, 70)
    compare(duplicate, first, 70)
    compare(first, ((101, 9, 15, 5),), 0)
    compare((), first, 0)
    compare(second, (), 0)
    compare((), (), 0)
    signed = ((1, 7, 8, -5), (1, 4, 1, 5), (2, 4, 1, -3))
    compare(signed, ((1, 7, 1, 1000000), (2, 4, 5, 3)), -9)

    rng = Random(48391)
    for i in range(420):
        left = make_table(rng, rng.randrange(10), i % 3 != 0)
        right = make_table(rng, rng.randrange(10), i % 3 != 0)
        compare(left, right)
        if i % 10 == 0:
            compare(left, left)
            compare(left, tuple(reversed(left)))


if __name__ == "__main__":
    main()
