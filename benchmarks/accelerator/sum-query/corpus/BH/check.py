"""Test ordered bindings, multiplicities and the line-gap identity."""

import ast
from inspect import getsource
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import SOURCE, direct, specialist


def syntax():
    assert type(SOURCE) is str and SOURCE.isascii()
    assert len(SOURCE) <= 800 and SOURCE.splitlines() == [SOURCE]
    statement, = ast.parse(SOURCE).body
    assert isinstance(statement, ast.Expr)
    definition, = ast.parse(getsource(direct)).body
    returned = definition.body[-1]
    assert isinstance(returned, ast.Return)
    assert ast.dump(returned.value) == ast.dump(statement.value)
    call = statement.value
    assert isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
    assert call.func.id == "sum" and not call.keywords
    gen, = call.args
    assert isinstance(gen, ast.GeneratorExp)
    short, long = gen.generators
    assert (short.iter.id, long.iter.id) == ("pages", "pages2")
    assert (short.target.id, long.target.id) == ("shorter", "longer")
    assert not short.ifs
    test, = long.ifs
    op, = test.ops
    assert isinstance(op, ast.Lt)
    assert isinstance(gen.elt.op, ast.Sub)
    a, b = gen.elt.left, gen.elt.right
    assert (a.value.id, b.value.id, a.slice.value, b.slice.value) == ("longer", "shorter", 3, 3)
    assert ast.dump(test.left) == ast.dump(b)
    assert [ast.dump(node) for node in test.comparators] == [ast.dump(a)]


def verify(first, second, known=None):
    data = {"pages": first, "pages2": second}
    answer = specialist(data)
    assert data["pages"] is first and data["pages2"] is second
    assert type(answer) is int and answer == direct(data)
    if known is not None:
        assert answer == known

    reverse = {"pages": second, "pages2": first}
    swapped = specialist(reverse)
    assert type(swapped) is int and swapped == direct(reverse)
    # Positive gaps minus negative gap magnitudes recover the signed total.
    assert answer - swapped == (
        len(first) * sum(r[3] for r in second) - len(second) * sum(r[3] for r in first)
    )


def rows(*sizes):
    return tuple((0, 0, 17, size) for size in sizes)


def main():
    syntax()
    same = rows(0, 2, 2, 7)
    verify(same, same, 21)
    verify(same, tuple((99, 1, 0, x) for x in (2, 7, 0, 2)), 21)
    verify(rows(0, 3, 3, 8), rows(2, 3, 7), 20)
    verify(rows(1, 1, 1), rows(1, 1), 0)
    verify(rows(8), rows(1, 1), 0)
    verify(rows(-1_000_000) * 40, rows(1_000_000) * 40, 3_200_000_000)
    verify((), same, 0)
    verify((), (), 0)

    rng = Random(9731)
    common = (-1_000_000, -2, -1, 0, 0, 1, 2, 1_000_000)

    def table():
        result = []
        for _ in range(rng.randrange(15)):
            if result and rng.randrange(4) == 0:
                result.append(rng.choice(result))
            else:
                result.append(tuple(
                    rng.choice(common) if rng.randrange(3) else rng.randint(-1_000_000, 1_000_000)
                    for _ in range(4)
                ))
        rng.shuffle(result)
        return tuple(result)

    for _ in range(350):
        first, second = table(), table()
        verify(first, second)
        verify(first, first)
    print("Passed syntax, hand examples, 350 independent table pairs and 350 shared bindings")


if __name__ == "__main__":
    main()
