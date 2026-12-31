"""Check the fixed query, independent edit scenarios and general integer tables."""

import ast
from pathlib import Path
from random import Random
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from workload import SOURCE, direct, specialist


def syntax():
    assert type(SOURCE) is str and SOURCE.isascii() and len(SOURCE) <= 800
    assert SOURCE.splitlines() == [SOURCE]
    tree = ast.parse((ROOT / "workload.py").read_text(encoding="utf-8"))
    static, = (node.value for node in tree.body if isinstance(node, ast.Assign)
               and any(isinstance(t, ast.Name) and t.id == "SOURCE" for t in node.targets))
    assert isinstance(static, ast.Constant) and static.value == SOURCE
    function, = (f for f in tree.body if isinstance(f, ast.FunctionDef) and f.name == "direct")
    returned, = (s.value for s in function.body if isinstance(s, ast.Return))
    statement, = ast.parse(SOURCE).body
    assert isinstance(statement, ast.Expr) and ast.dump(statement.value) == ast.dump(returned)
    assert isinstance(returned, ast.Call) and returned.func.id == "sum" and not returned.keywords
    query, = returned.args
    assert isinstance(query, ast.GeneratorExp)
    first, second = query.generators
    assert (first.target.id, first.iter.id) == ("folder", "folders")
    assert (second.target.id, second.iter.id) == ("page", "traffic")
    assert not first.ifs and not first.is_async and not second.is_async
    condition, = second.ifs
    assert len(condition.ops) == 1 and isinstance(condition.ops[0], ast.Eq)
    assert [(x.value.id, x.slice.value) for x in (condition.left, *condition.comparators)] == [
        ("page", 0), ("folder", 0)]


def check(folders, traffic, known=None):
    for table in (folders, traffic):
        assert type(table) is tuple
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -1_000_000 <= x <= 1_000_000 for x in row)
    data = {"traffic": traffic, "folders": folders}
    expected = direct(data)
    assert type(expected) is int
    if known is not None:
        assert expected == known, (expected, known)
    answer = specialist(data)
    assert type(answer) is int and answer == expected, (data, answer, expected)
    assert data == {"traffic": traffic, "folders": folders}
    return answer


def edit_scenarios():
    # For each save, visit every other source in its directory and count its
    # outgoing links individually. No folder-size multiplication is needed.
    for seed in range(32):
        rng = Random(31000 + seed)
        sources = []
        locations = (0, 93, 4001, 80201)
        for doc in range(1, 14):
            sources.append((rng.choice(locations), doc, rng.randrange(9), rng.randrange(9)))
        folders = []
        for directory in locations:
            size = sum(page[0] == directory for page in sources)
            if size:
                folders.append((directory, size, 6 * size, 72 * size))
        rng.shuffle(folders)
        rng.shuffle(sources)
        revisits = 0
        for directory, saved, _, _ in sources:
            for other, doc, links, _ in sources:
                if other == directory and doc != saved:
                    revisits += links
        check(tuple(folders), tuple(sources), revisits)


def random_pair(seed):
    rng = Random(seed)
    special = (-1_000_000, -99, -1, 0, 1, 88, 1_000_000)
    keys = special + tuple(rng.randint(-1_000_000, 1_000_000) for _ in range(3))
    common = rng.choice(keys)

    def value():
        if rng.randrange(2):
            return rng.choice(special)
        return rng.randint(-1_000_000, 1_000_000)

    def build(length):
        rows = []
        for j in range(length):
            if rows and rng.randrange(4) == 0:
                rows.append(rng.choice(rows))
            else:
                key = common if j == 0 or seed % 5 == 0 else rng.choice(keys)
                rows.append((key, value(), value(), value()))
        rng.shuffle(rows)
        return tuple(rows)

    left = 0 if seed % 19 == 0 else rng.randint(1, 13)
    right = 0 if seed % 23 == 0 else rng.randint(1, 13)
    return build(left), build(right)


def main():
    syntax()
    edit_scenarios()
    folders = ((91, 3, 1, 1), (4, 200, 0, 0), (91, 5, 2, 2))
    traffic = ((91, 2, -4, 8), (91, 2, -4, 8), (91, 9, 3, 1), (71, 9, 10, 0))
    check(folders, traffic, -30)
    check(folders * 2, traffic, -60)
    check(folders, traffic * 2, -60)
    check(folders, ((91, 0, 9, 0), (91, 0, -9, 0)), 0)
    check(((0, 1, 0, 0),), ((0, 1, 1_000_000, 0),), 0)
    check(folders, ((12, 2, 10, 0),), 0)
    check((), (), 0)
    for seed in range(360):
        left, right = random_pair(seed)
        amount = check(left, right)
        if seed % 9 == 1:
            check(left[::-1], right[::-1], amount)
    print("Passed the syntax check, 32 edit scenarios, 360 random pairs and boundary cases.")


if __name__ == "__main__":
    main()
