"""Check the two-table query on synthetic metadata only."""

import ast
from pathlib import Path
from random import Random
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import SOURCE, direct, specialist


def check_syntax():
    assert SOURCE.isascii() and len(SOURCE) <= 800 and SOURCE.splitlines() == [SOURCE]
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    constant, = [node.value for node in module.body if isinstance(node, ast.Assign)
                 and node.targets[0].id == "SOURCE"]
    assert isinstance(constant, ast.Constant) and constant.value == SOURCE
    function, = [node for node in module.body if isinstance(node, ast.FunctionDef)
                 and node.name == "direct"]
    statement, = ast.parse(SOURCE).body
    returned, = [node.value for node in function.body if isinstance(node, ast.Return)]
    assert ast.dump(statement.value) == ast.dump(returned)
    assert returned.func.id == "sum" and not returned.keywords
    generator, = returned.args
    assert isinstance(generator, ast.GeneratorExp)
    assert [(c.target.id, c.iter.id) for c in generator.generators] == [
        ("flow", "traffic"), ("page", "pages")
    ]


def check_pair(traffic, pages, expected=None):
    data = {"traffic": traffic, "pages": pages}
    for table in (traffic, pages):
        assert type(table) is tuple
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -1000000 <= x <= 1000000 for x in row)
    answer = direct(data)
    actual = specialist(data)
    assert type(answer) is type(actual) is int
    assert actual == answer, (data, actual, answer)
    if expected is not None:
        assert answer == expected
    assert tuple(data) == ("traffic", "pages")
    assert data["traffic"] is traffic and data["pages"] is pages


def directory_scan():
    pages = ((70, 3, 200, 10), (9, 3, 560, 20), (81, 4, 110, 13), (24, 0, 88, 5))
    references = ((70, 81), (9, 81), (9, 81), (81, 9), (24, 81), (70, 9))
    links = tuple(dict.fromkeys(references))
    directories = {doc: folder for doc, folder, _, _ in pages}
    lines = {doc: count for doc, _, _, count in pages}
    subtotals = {}
    for source, destination in links:
        folder = directories[source]
        subtotals[folder] = subtotals.get(folder, 0) + lines[destination]
    assert subtotals == {0: 13, 3: 46, 4: 20}
    traffic = tuple(
        (folder, doc, sum(s == doc for s, _ in links), sum(t == doc for _, t in links))
        for doc, folder, _, _ in reversed(pages)
    )
    check_pair(traffic, pages, sum(subtotals.values()))


def random_pair(seed):
    rng = Random(seed)
    extremes = (-1000000, -999999, -2, -1, 0, 1, 2, 999999, 1000000)
    shared = tuple(rng.choice(extremes) for _ in range(1 + seed % 5))

    def field():
        if rng.randrange(2):
            return rng.choice(extremes)
        return rng.randint(-1000000, 1000000)

    def table(key):
        rows = []
        for _ in range(rng.randrange(12)):
            if rows and rng.randrange(4) == 0:
                rows.append(rng.choice(rows))
                continue
            row = [field() for _ in range(4)]
            if rng.randrange(5):
                row[key] = rng.choice(shared)
            rows.append(tuple(row))
        rng.shuffle(rows)
        return tuple(rows)

    return table(1), table(0)


def main():
    check_syntax()
    directory_scan()
    for seed in range(360):
        check_pair(*random_pair(seed))

    # Independent bindings can refer to the same immutable table.
    shared = ((1, 2, 0, 3), (2, 1, 0, 5), (1, 1, 0, -2))
    check_pair(shared, shared, 18)
    check_pair((), shared, 0)
    check_pair(shared, (), 0)
    check_pair((), (), 0)
    check_pair(((8, -2, 0, -7),), ((-2, 0, 0, 9), (-2, 0, 0, 9)), -126)
    check_pair(((8, -2, 0, -7), (9, -2, 0, 7)), ((-2, 0, 0, 9),), 0)
    check_pair(((0, 7, 0, 0),) * 3, ((7, 0, 0, 40),) * 3, 0)
    check_pair(((0, 7, 0, 5), (0, 7, 0, -5)), ((7, 0, 0, 40),) * 3, 0)

    # Check an exact total outside signed 64-bit range without visiting pairs.
    m, repeats = 1000000, 4096
    data = {"traffic": ((0, m, 0, -m),) * repeats, "pages": ((m, 0, 0, m),) * repeats}
    total = specialist(data)
    assert type(total) is int and total == -(m * repeats) ** 2 < -(2 ** 63)
    print("Syntax, source-directory scan, 360 random pairs and boundary checks passed.")


if __name__ == "__main__":
    main()
