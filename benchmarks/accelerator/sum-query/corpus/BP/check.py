"""Check the published query and compare independent page bindings."""

import ast
from inspect import getsource
from itertools import product
from os.path import abspath, dirname
from random import Random
import sys

sys.path.insert(0, dirname(abspath(__file__)))
from workload import SOURCE, direct, specialist


def check_source():
    assert SOURCE.isascii() and len(SOURCE) <= 800 and SOURCE.splitlines() == [SOURCE]
    query = ast.parse(SOURCE, mode="eval").body
    function = ast.parse(getsource(direct)).body[0]
    result = function.body[-1]
    assert isinstance(result, ast.Return)
    assert ast.dump(result.value) == ast.dump(query)
    assert query.func.id == "sum"
    clauses = query.args[0].generators
    assert [clause.iter.id for clause in clauses] == ["pages", "pages2"]


def verify(left, right, expected=None):
    data = {"pages": left, "pages2": right}
    answer = direct(data)
    actual = specialist(data)
    assert type(answer) is int and type(actual) is int
    assert answer == actual, (left, right, answer, actual)
    assert expected is None or actual == expected
    assert data["pages"] is left and data["pages2"] is right
    return actual


def rows(lengths):
    return tuple((0, 9, 100, length) for length in lengths)


def random_table(rng):
    def value():
        return rng.choice((-1_000_000, -1, 0, 1, 1_000_000, rng.randint(-30, 30)))

    table = []
    for _ in range(rng.randrange(14)):
        if table and rng.randrange(4) == 0:
            table.append(rng.choice(table))
        else:
            table.append(tuple(value() for _ in range(4)))
    rng.shuffle(table)
    return tuple(table)


def check():
    check_source()
    a, b = rows((3, 5, 8)), rows((3, 3, 9))
    verify(a, b, 42)
    verify(b, a, 33)
    verify(a, a, 30)
    verify(a, rows((3, 5, 8)), 30)
    verify(a, (), 0)
    verify((), b, 0)
    verify(rows((1_000_000,)), rows((-1_000_000,) * 3), 18_000_000)
    verify(rows((9, 9, 9)), rows((9, 9)), 0)

    tiny = [rows(seq) for n in range(4) for seq in product((-1, 0, 1), repeat=n)]
    for left, right in product(tiny, repeat=2):
        expected = 3 * sum(max(0, x[3] - y[3]) for x, y in product(left, right))
        verify(left, right, expected)

    rng = Random(27031)
    for _ in range(320):
        left = random_table(rng)
        right = random_table(rng)
        forward = verify(left, right)
        backward = verify(right, left)
        # The two directed excesses differ by the sum of signed gaps.
        net = len(right) * sum(x[3] for x in left) - len(left) * sum(y[3] for y in right)
        assert forward - backward == 3 * net
        shared = verify(left, left)
        verify(left, left[::-1], shared)
    print("Passed source check, fixed examples, 1600 tiny pairs and 320 random pairs.")


if __name__ == "__main__":
    check()
