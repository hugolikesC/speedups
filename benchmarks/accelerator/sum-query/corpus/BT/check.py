"""Cross-check independent layouts, repeated rows and a shared snapshot."""

import ast
from pathlib import Path
from random import Random
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import SOURCE, direct, specialist


def check_source():
    assert type(SOURCE) is str and len(SOURCE) <= 800
    assert SOURCE.isascii() and SOURCE.isprintable()
    text = (HERE / "workload.py").read_text(encoding="utf-8")
    module = ast.parse(text)
    func, = (node for node in module.body
             if isinstance(node, ast.FunctionDef) and node.name == "direct")
    ret, = (node for node in func.body if isinstance(node, ast.Return))
    query = ast.parse(SOURCE, mode="eval").body
    assert ast.dump(query) == ast.dump(ret.value)
    assert query.func.id == "sum"
    gen, = query.args
    assert [loop.iter.id for loop in gen.generators] == ["layout", "layout2"]
    assert [loop.target.id for loop in gen.generators] == ["left", "right"]
    assert [len(loop.ifs) for loop in gen.generators] == [0, 1]


def check_pair(first, second, answer=None):
    for table in (first, second):
        assert type(table) is tuple
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(field) is int and abs(field) <= 1000000 for field in row)
    if answer is None:
        answer = 0
        for _, length, _, width in first:
            for _, other_length, _, other_width in second:
                if length == other_length:
                    answer += (width - other_width) ** 2
    for a, b in ((first, second), (second, first)):
        data = {"layout": a, "layout2": b}
        for method in (direct, specialist):
            actual = method(data)
            assert type(actual) is int and actual == answer, (method.__name__, data, actual, answer)
            assert data["layout"] is a and data["layout2"] is b


def sample(rng, size, keys):
    rows = []
    for i in range(size):
        if i and rng.randrange(4) == 0:
            rows.append(rng.choice(rows))
        else:
            width = rng.choice((-1000000, -1, 0, 1, 1000000, rng.randint(-500, 500)))
            rows.append((rng.randrange(-2, 3), rng.choice(keys), rng.randrange(-3, 5), width))
    rng.shuffle(rows)
    return tuple(rows)


def main():
    check_source()
    a = ((11, 4, 0, 5), (11, 4, 0, 5), (3, 0, 1, 1))
    b = ((11, 4, 5, 2), (4, 4, 0, 7), (33, 0, 2, 4))
    check_pair(a, b, 35)  # Two copies of 9 + 4 and a separate 9.
    check_pair(a, (), 0)
    check_pair((), (), 0)
    check_pair(a, ((11, 5, 0, 5),), 0)
    check_pair(((0, -1000000, 0, -1000000),), ((0, -1000000, 0, 1000000),), 4000000000000)
    shared = ((5, 7, 0, 2), (5, 7, 0, 5), (5, 7, 0, 5))
    check_pair(shared, shared, 36)
    check_pair(shared, tuple(row for row in shared), 36)

    rng = Random(709)
    keys = (-1000000, -3, -1, 0, 1, 9, 1000000)
    for i in range(400):
        choices = (rng.choice(keys),) if i % 5 == 0 else keys
        first = sample(rng, rng.randrange(13), choices)
        second = sample(rng, rng.randrange(13), choices)
        check_pair(first, second)
        if i % 10 == 0:
            check_pair(first, first)
    print("Source tree, seven hand cases, 400 independent pairs and 40 shared layouts passed.")


if __name__ == "__main__":
    main()
