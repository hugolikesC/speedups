"""Check the query syntax and its results on synthetic section records."""

import ast
from pathlib import Path
from random import Random
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import SOURCE, direct, specialist


def check_source():
    assert SOURCE.isascii() and len(SOURCE) <= 800 and SOURCE.splitlines() == [SOURCE]
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    function, = (f for f in module.body if isinstance(f, ast.FunctionDef) and f.name == "direct")
    statement, = (node for node in ast.walk(function) if isinstance(node, ast.Return))
    expression = ast.parse(SOURCE, mode="eval").body
    assert ast.dump(expression) == ast.dump(statement.value)
    assert isinstance(expression, ast.Call) and expression.func.id == "sum"
    generator, = expression.args
    assert isinstance(generator, ast.GeneratorExp)
    assert [loop.iter.id for loop in generator.generators] == ["sections", "sections2"]


def compare(pages, peers, expected=None):
    data = {"sections": pages, "sections2": peers}
    actual = direct(data)
    result = specialist(data)
    assert type(actual) is int and type(result) is int
    assert result == actual, (pages, peers, actual, result)
    if expected is not None:
        assert actual == expected, (pages, peers, actual, expected)
    assert len(data) == 2 and data["sections"] is pages and data["sections2"] is peers
    return result


def examples():
    pages = tuple((71, 3, h, 40) for h in (0, 2, 2, 5))
    peers = tuple((71, 8, h, 90) for h in (-1, 2, 3))
    compare((), (), 0)
    compare(pages, (), 0)
    compare((), peers, 0)
    compare(pages, peers, 18)
    compare(peers, pages, 7)
    compare(pages, pages, 15)
    compare(pages, tuple(reversed(pages)), 15)
    compare(pages[1:3], pages[1:3], 0)
    compare(((1, 0, 1_000_000, 4),) * 3, ((1, 0, -1_000_000, 2),) * 2, 12_000_000)
    compare(((0, 1, -2, 0),), ((0, 2, -3, 0), (0, 2, -1, 0)), 1)


def random_table(rng):
    rows = []
    for _ in range(rng.randrange(17)):
        if rows and rng.randrange(4) == 0:
            rows.append(rng.choice(rows))
            continue
        h = rng.randint(-6, 6) if rng.randrange(3) else rng.randint(-1_000_000, 1_000_000)
        rows.append((rng.randrange(6), rng.randrange(4), h, rng.randint(-1_000_000, 1_000_000)))
    rng.shuffle(rows)
    return tuple(rows)


def randomized():
    rng = Random(67418)
    for _ in range(300):
        pages = random_table(rng)
        peers = random_table(rng)
        forward = compare(pages, peers)
        backward = compare(peers, pages)
        # Opposite positive gaps subtract to the full signed difference.
        assert forward - backward == (
            len(peers) * sum(row[2] for row in pages)
            - len(pages) * sum(row[2] for row in peers)
        )
        compare(pages, pages)


if __name__ == "__main__":
    check_source()
    examples()
    randomized()
    print("Source matches direct. Ten examples and 300 random table pairs passed in both orders and with shared input.")
