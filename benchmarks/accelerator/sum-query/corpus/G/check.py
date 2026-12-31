"""Check syntax and results on small synthetic document tables."""

import ast
import inspect
import sys
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import SOURCE, direct, specialist


def check_source():
    assert SOURCE.isascii() and len(SOURCE) <= 800 and SOURCE.splitlines() == [SOURCE]
    query = ast.parse(SOURCE, mode="eval").body
    function = ast.parse(inspect.getsource(direct)).body[0]
    returned = function.body[-1]
    assert isinstance(returned, ast.Return)
    assert ast.dump(query) == ast.dump(returned.value)
    assert isinstance(query, ast.Call) and query.func.id == "sum"
    clauses = query.args[0].generators
    assert [clause.iter.id for clause in clauses] == ["pages", "pages2"]


def verify(left, right, expected=None):
    data = {"pages": left, "pages2": right}
    answer = direct(data)
    result = specialist(data)
    assert type(answer) is type(result) is int
    assert answer == result, (left, right, answer, result)
    if expected is not None:
        assert answer == expected, (answer, expected)
    # The squared gap is symmetric even for two distinct bindings.
    swapped = {"pages": right, "pages2": left}
    assert direct(swapped) == specialist(swapped) == answer


def boundaries():
    a = ((1, 0, 4, 12), (2, 0, 7, 14), (3, 0, 10, 16), (4, 9, 100, 5))
    b = ((1, 0, 1, 1), (1, 0, 1, 1), (4, 9, 97, 5), (0, 1, 1, 12))
    verify((), (), 0)
    verify(a, (), 0)
    verify(a, a, 108)
    verify(a, tuple(list(a)), 108)
    verify(a, b, 261)
    verify(a, b[-1:], 0)
    verify(a[:1], a[:1] * 4, 0)
    m = 1_000_000
    verify(((7, -m, -m, 0),) * 2, ((7, -m, m, -m),) * 3, 24 * m * m)


def make_table(rng):
    rows = []
    for _ in range(rng.randrange(13)):
        if rows and rng.randrange(4) == 0:
            rows.append(rng.choice(rows))
        else:
            rows.append((rng.randint(-2, 3),
                         rng.choice((-1_000_000, -1, 0, 1, 1_000_000)),
                         rng.randint(-1_000_000, 1_000_000),
                         rng.randint(-50, 50)))
    rng.shuffle(rows)
    return tuple(rows)


def main():
    check_source()
    boundaries()
    rng = Random(2718)
    for _ in range(512):
        left = make_table(rng)
        right = make_table(rng)
        verify(left, right)
        verify(left, left)
    print("Passed source check, fixed examples, 512 independent pairs and 512 self-joins.")


if __name__ == "__main__":
    main()
