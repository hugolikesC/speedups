"""Check the written expression and its two implementations on synthetic rows."""

import ast
import inspect
import sys
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import SOURCE, direct, specialist


def check_source():
    assert type(SOURCE) is str and len(SOURCE) <= 800 and SOURCE.splitlines() == [SOURCE]
    expression = ast.parse(SOURCE, mode="eval").body
    returned = ast.parse(inspect.getsource(direct)).body[0].body[-1]
    assert isinstance(returned, ast.Return)
    assert ast.dump(expression) == ast.dump(returned.value)
    assert isinstance(expression, ast.Call) and expression.func.id == "sum"
    generator, = expression.args
    assert isinstance(generator, ast.GeneratorExp)
    assert [clause.iter.id for clause in generator.generators] == ["pages", "counts"]


def check(pages, counts, hand=None):
    data = {"pages": pages, "counts": counts}
    for table in data.values():
        assert type(table) is tuple
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1000000 for x in row)
    answer = direct(data)
    result = specialist(data)
    assert type(answer) is type(result) is int
    if hand is not None:
        assert answer == hand
    assert answer == result, (data, answer, result)
    assert data == {"pages": pages, "counts": counts}
    return answer


def fixed_checks():
    pages = ((4, 1, 987, 10), (12, 0, 100, 4), (4, 7, 453, 12))
    counts = ((4, 3, 2, 3), (4, 7, 0, 2), (12, 5, 0, 1), (91, 3, 6, 8))
    check(pages, counts, 22 * 5 + 4)
    check(pages + pages, counts, 2 * (22 * 5 + 4))
    check(pages, counts[-1:], 0)
    check((), counts, 0)
    check(pages, (), 0)
    check((), (), 0)
    check(pages, ((4, 9, 1, -6), (4, 3, 2, 6)), 0)
    check(pages, ((4, 3, 2, 0), (12, 0, 5, -2)), -8)
    check(((-1000000, 0, 1, 1000000),) * 3,
          ((-1000000, 1, 1, -1000000),) * 4, -12000000000000)


def random_checks():
    rng = Random(42107)

    def table(ids, size):
        rows = []
        for _ in range(size):
            if rows and rng.randrange(5) == 0:
                rows.append(rng.choice(rows))
            else:
                rows.append((rng.choice(ids), rng.randint(-20, 20), rng.randint(-50, 50),
                             rng.choice((0, -1, 1, rng.randint(-1000000, 1000000)))))
        rng.shuffle(rows)
        return tuple(rows)

    for i in range(400):
        keys = tuple(rng.sample(range(-1000000, 1000001), rng.randint(2, 10)))
        pages = table(keys[:-1], rng.randrange(14))
        counts = table(keys[1:], rng.randrange(14))
        answer = check(pages, counts)
        if i % 10 == 0:
            check(pages[::-1], counts[::-1], answer)
            check(pages * 2, counts * 2, 4 * answer)


if __name__ == "__main__":
    check_source()
    fixed_checks()
    random_checks()
