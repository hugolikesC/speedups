"""Validate the literal query and recount vacant seats individually."""

import ast
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import workload


def check_source():
    text = workload.SOURCE
    assert type(text) is str and len(text) <= 800
    assert all(" " <= char <= "~" for char in text)
    tree = ast.parse(text)
    assert len(tree.body) == 1 and isinstance(tree.body[0], ast.Expr)
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    direct, = (node for node in module.body
               if isinstance(node, ast.FunctionDef) and node.name == "direct")
    result = direct.body[-1]
    assert isinstance(result, ast.Return)
    query = tree.body[0].value
    assert ast.dump(query) == ast.dump(result.value)
    assert len(query.args[0].generators) == 3
    assert isinstance(query.args[0].generators[2].ifs[0].ops[0], ast.Gt)


def schema(seed, n):
    data = workload.generate(seed, n)
    assert type(data) is dict and set(data) == {"requests", "departures", "bays"}
    assert data == workload.generate(seed, n)
    for table in data.values():
        assert type(table) is tuple and len(table) == n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -1000000 <= x <= 1000000 for x in row)
    parties = Counter()
    services = Counter()
    seats = Counter()
    for corridor, size, _, _ in data["requests"]:
        assert 1 <= size <= 6
        parties[corridor] += 1
    for corridor, boarding, walk, _ in data["departures"]:
        assert boarding > walk > 0
        services[corridor] += 1
    for capacity, _, _, _ in data["bays"]:
        assert 2 <= capacity <= 8
        seats[capacity] += 1
    assert parties.keys() == services.keys()
    assert seats[4] >= 1
    if n >= 16:
        assert len(services) > 1
        assert min(parties.values()) >= 2 and min(services.values()) >= 2
        assert seats[2] and seats[6]
    return data


def recount(data):
    # Each eligible train adds one waiting interval to the corridor.
    minutes = Counter()
    for corridor, boarding, walk, _ in data["departures"]:
        minutes[corridor] += len(range(walk, boarding))
    # Give the guide seat zero and the travellers seats 1 through size.
    # No seats remain if the party fills the bay or cannot fit.
    total = 0
    for corridor, size, _, _ in data["requests"]:
        for capacity, _, _, _ in data["bays"]:
            for _ in range(size + 1, capacity):
                total += minutes[corridor]
    return total


def main():
    check_source()
    example = {
        "requests": ((1, 2, 1, 1), (2, 4, 1, 2), (1, 2, 1, 3)),
        "departures": ((1, 20, 5, 5), (1, 15, 3, 1), (2, 30, 6, 8)),
        "bays": ((2, 1, 1, 1), (4, 1, 1, 2), (6, 1, 1, 3)),
    }
    # Two parties leave four seats idle over 27 minutes of alternatives.
    # The other party leaves one seat idle for 24 minutes.
    assert workload.direct(example) == recount(example) == 240
    for seed in (-76, 0, 1, 2, 57, 8021):
        for n in (1, 2, 3, 5, 6, 7, 9, 12, 13, 16, 19, 27):
            data = schema(seed, n)
            observed = workload.direct(data)
            assert type(observed) is int and observed == recount(data), (seed, n)
    for n in (257, 8192):
        schema(114, n)


if __name__ == "__main__":
    main()
