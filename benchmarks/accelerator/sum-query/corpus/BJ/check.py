"""Use synthetic, independently populated left and right collections."""

import ast
import inspect
import sys
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import SOURCE, direct, specialist


def syntax():
    assert SOURCE.isascii() and SOURCE.splitlines() == [SOURCE] and len(SOURCE) <= 800
    query = ast.parse(SOURCE, mode="eval").body
    function = ast.parse(inspect.getsource(direct)).body[0]
    assert isinstance(function.body[-1], ast.Return)
    assert ast.dump(query) == ast.dump(function.body[-1].value)
    assert isinstance(query, ast.Call) and query.func.id == "sum"
    assert len(query.args) == 1 and not query.keywords
    gen = query.args[0]
    assert isinstance(gen, ast.GeneratorExp) and len(gen.generators) == 2
    assert [g.iter.id for g in gen.generators] == ["sections", "sections2"]
    assert [g.target.id for g in gen.generators] == ["left", "right"]
    assert all(not g.ifs and not g.is_async for g in gen.generators)


def verify(a, b, hand=None):
    data = {"sections": a, "sections2": b}
    actual = direct(data)
    result = specialist(data)
    assert type(actual) is type(result) is int
    assert result == actual, (a, b, result, actual)
    if hand is not None:
        assert actual == hand
    assert len(data) == 2 and data["sections"] is a and data["sections2"] is b
    assert specialist({"sections": b, "sections2": a}) == actual


def sample(rng, count):
    rows = []
    values = (-1_000_000, -9, -2, -1, 0, 0, 1, 3, 20, 1_000_000)
    for _ in range(count):
        if rows and rng.randrange(4) == 0:
            rows.append(rng.choice(rows))
        else:
            headings = rng.choice(values)
            lines = rng.choice(values) if rng.randrange(2) else rng.randint(-1_000_000, 1_000_000)
            rows.append((rng.randrange(-2, 3), rng.randrange(-3, 4), headings, lines))
    rng.shuffle(rows)
    return tuple(rows)


def check():
    syntax()
    a = ((7, 3, 2, 8), (7, 3, 2, 8), (42, 1, 0, 10))
    b = ((7, 2, 1, 5), (10, 4, 3, 8))
    verify(a, b, 2 * 45 + 75 + 20)
    verify(a, a, 64)
    verify((), b, 0)
    verify(a, (), 0)
    verify((), (), 0)
    verify(((1, 1, 0, 5),), ((1, 1, 0, 2),), 18)
    verify(((0, 1, -6, 5),), ((0, 1, 1, 1),), -48)
    m = 1_000_000
    verify(((0, 0, m, m),) * 2, ((0, 0, m, -m),), 2 * (2 + 2 * m) * (2 * m) ** 2)

    rng = Random(4019)
    for _ in range(512):
        left = sample(rng, rng.randrange(10))
        right = sample(rng, rng.randrange(10))
        verify(left, right)


if __name__ == "__main__":
    check()
    print("All source, independent table and shared table checks passed")
