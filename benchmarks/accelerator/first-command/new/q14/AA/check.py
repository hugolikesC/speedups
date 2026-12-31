"""Verify the literal terrace bill and its closed form."""

import ast
from math import comb
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import workload


def check_text():
    text = workload.SOURCE
    assert type(text) is str and text.isascii() and len(text) <= 800
    assert text.splitlines() == [text]
    statement, = ast.parse(text).body
    assert isinstance(statement, ast.Expr)
    module = ast.parse(Path(workload.__file__).read_text(encoding="utf-8"))
    direct, = (node for node in module.body
               if isinstance(node, ast.FunctionDef) and node.name == "direct")
    returned, = (node.value for node in direct.body if isinstance(node, ast.Return))
    assert ast.dump(statement.value) == ast.dump(returned)
    assert returned.func.id == "sum"
    body, = returned.args
    assert isinstance(body, ast.GeneratorExp)
    assert len(body.generators) == 3
    assert sum(1 for _ in ast.walk(body.elt)) <= 50
    indices = tuple(loop.target.id for loop in body.generators)
    assert len(set(indices)) == 3
    for loop, bound in zip(body.generators, ("n", "flight + 1", "flight + tread + 2")):
        assert not loop.ifs and loop.iter.func.id == "range"
        stop, = loop.iter.args
        assert ast.dump(stop) == ast.dump(ast.parse(bound).body[0].value)
    used = {node.id for node in ast.walk(body) if isinstance(node, ast.Name)}
    assert used - set(indices) - {"range"} == set(workload.generate(0, 0))


def extrapolate(params):
    # A linear charge summed across a tread is quadratic at most.
    # The next two sums raise the degree to at most four. Newton's
    # forward formula therefore needs only the first five direct bills.
    row = tuple(workload.direct(dict(params, n=i)) for i in range(5))
    total = 0
    for degree in range(5):
        total += comb(params["n"], degree) * row[0]
        row = tuple(b - a for a, b in zip(row, row[1:]))
    return total


def check():
    check_text()
    checked = 0
    for seed in range(-48, 48):
        for n in range(9):
            params = workload.generate(seed, n)
            assert type(params) is dict and params == workload.generate(seed, n)
            assert set(params) == {"n", "bedding", "climb", "crossing"}
            assert params["n"] == n
            assert all(type(value) is int for value in params.values())
            assert all(0 < value <= 10**6 for key, value in params.items() if key != "n")
            before = params.copy()
            bill = workload.direct(params)
            answer = workload.specialist(params)
            assert type(bill) is type(answer) is int
            assert answer == bill and params == before, (seed, n)
            checked += 1

    # At these rates, the three treads cost 158, 240 and 336 person-seconds.
    hand = {"n": 2, "bedding": 75, "climb": 3, "crossing": 2}
    assert workload.direct(hand) == workload.specialist(hand) == 158 + 240 + 336
    for seed in (-1, 0, 37, 88):
        for n in (10**12 - 1, 10**12):
            params = workload.generate(seed, n)
            assert params["n"] == n
            actual = workload.specialist(params)
            assert type(actual) is int and actual == extrapolate(params), (seed, n)
    print(checked, "small cases, eight large cases, hand bill and syntax checked")


if __name__ == "__main__":
    check()
