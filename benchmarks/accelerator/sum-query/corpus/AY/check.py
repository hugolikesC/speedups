"""Check the static query and compare two ways of counting line visits."""

import ast
import inspect
import os
from random import Random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import SOURCE, direct, specialist


def check_source():
    assert SOURCE.isascii() and SOURCE.splitlines() == [SOURCE] and len(SOURCE) <= 800
    statement, = ast.parse(SOURCE).body
    definition, = ast.parse(inspect.getsource(direct)).body
    result = definition.body[-1]
    assert isinstance(statement, ast.Expr) and isinstance(result, ast.Return)
    assert ast.dump(statement.value) == ast.dump(result.value)
    call = statement.value
    assert isinstance(call, ast.Call) and call.func.id == "sum" and not call.keywords
    expression, = call.args
    assert isinstance(expression, ast.GeneratorExp)
    outer, inner = expression.generators
    assert (outer.iter.id, inner.iter.id) == ("pages", "counts")
    assert not outer.ifs and len(inner.ifs) == 1
    assert isinstance(inner.ifs[0].ops[0], ast.Eq)
    assert isinstance(expression.elt.op, ast.Mult)


def check(pages, counts, known=None):
    data = {"pages": pages, "counts": counts}
    for table in data.values():
        assert type(table) is tuple
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -1000000 <= x <= 1000000 for x in row)
    expected = direct(data)
    actual = specialist(data)
    assert type(expected) is int and type(actual) is int
    assert actual == expected, (data, actual, expected)
    if known is not None:
        assert actual == known
    assert data == {"pages": pages, "counts": counts}


def hand_cases():
    long_page = (81, 6, 980000, 88000)
    short_page = (3, 1, 345, 12)
    four_links = (81, 17, 4, 11)
    no_links = (3, 2, 0, 90)
    check((), (), 0)
    check((long_page,), (), 0)
    check((), (four_links,), 0)
    check((long_page,), (no_links,), 0)
    check((long_page, short_page), (no_links, four_links), 352000)

    # Duplicates of both keys and complete rows on either indexed side.
    pages = ((71, 0, 90, 7), (71, 1, 60, 5), (71, 1, 60, 5))
    counts = ((71, 9, 2, 1), (71, 4, -1, 6), (71, 9, 2, 1))
    check(pages, counts, 51)
    check(pages, counts + (no_links,), 51)
    check(pages + (long_page,), counts, 51)
    check(pages, ((71, 1, 4, 0), (71, 2, -4, 0)), 0)
    check(((-1000000, 1, 0, 1000000),) * 3,
          ((-1000000, 0, -1000000, 1),) * 2, -6000000000000)


def random_cases():
    rng = Random(812933)
    extremes = (-1000000, -999999, -1, 0, 1, 999999, 1000000)

    def field():
        if rng.randrange(3):
            return rng.randint(-1000000, 1000000)
        return rng.choice(extremes)

    def table(keys, n, unique):
        rows = []
        for i in range(n):
            if not unique and rows and rng.randrange(5) == 0:
                rows.append(rng.choice(rows))
            else:
                doc = keys[i] if unique else rng.choice(keys)
                rows.append((doc, field(), field(), field()))
        rng.shuffle(rows)
        return tuple(rows)

    for trial in range(400):
        unique = trial % 4 == 0
        if unique:
            keys = rng.sample(range(-1000000, 1000001), 18)
        else:
            keys = [-1000000, -1, 0, 1000000, field()]
        p = 0 if trial % 23 == 0 else rng.randint(1, 18)
        c = 0 if trial % 19 == 0 else rng.randint(1, 18)
        pages = table(keys, p, unique)
        counts = table(keys, c, unique)
        check(pages, counts)


if __name__ == "__main__":
    check_source()
    hand_cases()
    random_cases()
