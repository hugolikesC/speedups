"""Check the literal query, direct comprehension and grouped calculation."""

import ast
from inspect import getsource
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import SOURCE, direct, specialist


def check_query():
    assert SOURCE.isascii() and SOURCE.splitlines() == [SOURCE] and len(SOURCE) <= 800
    statement, = ast.parse(SOURCE).body
    function, = ast.parse(getsource(direct)).body
    returned = function.body[-1]
    assert isinstance(statement, ast.Expr) and isinstance(returned, ast.Return)
    assert ast.dump(statement.value) == ast.dump(returned.value)
    loops = statement.value.args[0].generators
    assert [loop.iter.id for loop in loops] == ["sections", "sections2"]


def verify(left, right, expected=None):
    data = {"sections": left, "sections2": right}
    baseline = direct(data)
    result = specialist(data)
    assert type(baseline) is type(result) is int
    assert result == baseline, (data, result, baseline)
    if expected is not None:
        assert result == expected, (data, result, expected)
    assert len(data) == 2 and data["sections"] is left and data["sections2"] is right
    return result


def table(rng):
    rows = []
    for _ in range(rng.randrange(10)):
        if rows and rng.randrange(4) == 0:
            rows.append(rng.choice(rows))
        else:
            rows.append((rng.randrange(-2, 4), rng.choice((-999999, -1, 0, 1, 7, 7)),
                         rng.randrange(-15, 16), rng.randrange(-60, 61)))
    rng.shuffle(rows)
    return tuple(rows)


def main():
    check_query()
    first = (7, 3, 1, 4)
    second = (7, 8, 2, 6)
    verify((), (), 0)
    verify((first,), (), 0)
    verify((), (first,), 0)
    verify((first,), ((9, 2, 3, 12),), 0)
    verify((first,), ((9, 3, 9, 4),), 0)
    verify((first,), (second,), 4)
    verify((first,) * 2, (second,) * 3 + ((7, 3, 9, 4),), 24)
    verify(((0, 3, 4, 0),), ((0, 1, 0, 5),), 400)
    m = 1_000_000
    verify(((-m, m, m, -m),), ((-m, -m, m, m),), 4 * 10**24)

    snapshot = (first, second, second)
    verify(snapshot, snapshot, 16)
    verify(snapshot, tuple(list(snapshot)), 16)
    verify(snapshot, snapshot[::-1], 16)
    verify(snapshot, snapshot[:-1] + ((7, 8, 2, 8),), 12)

    rng = Random(72841)
    for i in range(320):
        left = table(rng)
        right = table(rng)
        result = verify(left, right)
        verify(right, left, result)
        if i % 8 == 0:
            self_result = verify(left, left)
            verify(left, left[::-1], self_result)
    print("Query syntax, hand totals and 320 independent table pairs passed.")


if __name__ == "__main__":
    main()
