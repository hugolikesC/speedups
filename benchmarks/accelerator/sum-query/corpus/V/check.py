"""Synthetic checks for independent traffic bindings and shared snapshots."""

import ast
import inspect
import sys
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import SOURCE, direct, specialist


def check_source():
    assert len(SOURCE) <= 800 and SOURCE.splitlines() == [SOURCE]
    statement, = ast.parse(SOURCE).body
    function, = ast.parse(inspect.getsource(direct)).body
    result = function.body[-1]
    assert isinstance(statement, ast.Expr) and isinstance(result, ast.Return)
    assert ast.dump(statement.value) == ast.dump(result.value)
    generator, = statement.value.args
    assert [clause.iter.id for clause in generator.generators] == ["traffic", "traffic2"]


def check(left, right, known=None):
    data = {"traffic": left, "traffic2": right}
    expected = direct(data)
    actual = specialist(data)
    assert type(actual) is int and actual == expected, (left, right, actual, expected)
    assert actual >= 0
    if known is not None:
        assert actual == known
    assert data == {"traffic": left, "traffic2": right}


def random_table(rng, size):
    rows = []
    for _ in range(size):
        if rows and rng.randrange(4) == 0:
            rows.append(rng.choice(rows))
            continue
        directory = rng.choice((-1_000_000, -7, 0, 0, 17, 1_000_000))
        document = rng.randint(-3, 3)
        outgoing = rng.randint(-1_000_000, 1_000_000)
        incoming = rng.choice((-1_000_000, -2, 0, 1, 1_000_000,
                               rng.randint(-1_000_000, 1_000_000)))
        rows.append((directory, document, outgoing, incoming))
    rng.shuffle(rows)
    return tuple(rows)


def main():
    check_source()
    left = ((7, 22, 8, 1), (7, 22, 8, 1), (-9, 5, 1, 100), (7, 90, 3, 4))
    right = ((7, 22, 0, 3), (1, 90, 3, 5), (7, 22, 0, 3), (7, 10, 4, -1))
    # Two peers each contribute 4 + 4 + 1. The third contributes 4 + 4 + 25.
    check(left, right, 51)
    check(right, left, 51)
    check(left, left, 36)
    check(left, tuple(reversed(left)), 36)
    check(left[:1], right[1:2], 0)
    check(left, (), 0)
    check((), right, 0)
    check((), (), 0)
    check(((0, 0, 0, -1_000_000),) * 3, ((0, 0, 0, 1_000_000),) * 4,
          12 * 2_000_000**2)

    rng = Random(88431)
    for trial in range(320):
        a = random_table(rng, 0 if trial % 17 == 0 else rng.randint(1, 11))
        b = random_table(rng, 0 if trial % 19 == 0 else rng.randint(1, 11))
        check(a, b)
        check(b, a)
        check(a, a)
        check(a, tuple(list(a)))
    print("Passed syntax, hand examples and 320 random pairs with binding variants.")


if __name__ == "__main__":
    main()
