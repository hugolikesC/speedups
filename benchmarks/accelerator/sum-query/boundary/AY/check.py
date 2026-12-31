"""Validate the source and count individual crew tasks on small inputs."""

import ast
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import SOURCE, direct, generate


def check_source():
    tree = ast.parse((HERE / "workload.py").read_text(encoding="ascii"))
    function, = (f for f in tree.body
                 if isinstance(f, ast.FunctionDef) and f.name == "direct")
    result, = (node.value for node in function.body if isinstance(node, ast.Return))
    assert type(SOURCE) is str and SOURCE.isascii() and len(SOURCE) <= 800
    assert "\n" not in SOURCE and "\r" not in SOURCE
    assert ast.dump(ast.parse(SOURCE, mode="eval").body) == ast.dump(result)


def checked_data(seed, n):
    data = generate(seed, n)
    assert type(data) is dict and set(data) == {"tickets", "benches"}
    assert data == generate(seed, n)
    for table in data.values():
        assert type(table) is tuple and len(table) == n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(value) is int and 0 < value <= 1_000_000 for value in row)
    return data


def crew_seconds(data):
    total = 0
    for setting, reset, cut, crew in data["benches"]:
        for depth, samples, load, inspect in data["tickets"]:
            if depth == setting:
                continue
            for _ in range(crew):
                total += reset
                for _ in range(samples):
                    total += load
                    total += cut
                total += inspect
    return total


def main():
    check_source()
    # Identical records still represent separate observations.
    ticket = (280, 2, 10, 15)
    bench = (300, 30, 5, 2)
    assert direct({"tickets": (ticket,), "benches": ((280, 30, 5, 2),)}) == 0
    assert direct({"tickets": (ticket, ticket), "benches": (bench, bench)}) == 600
    for seed in (0, 1, 2, 41, -19, 10**25 + 51):
        for n in (1, 2, 3, 4, 5, 7, 8, 11, 16, 20):
            data = checked_data(seed, n)
            got = direct(data)
            assert type(got) is int and got == crew_seconds(data)
            assert n == 1 or got > 0
            if n >= 16:
                for left, right in (("tickets", "benches"), ("benches", "tickets")):
                    degrees = [sum(x[0] != y[0] for y in data[right]) for x in data[left]]
                    assert sum(degree > 1 for degree in degrees) >= 2
    for seed in (0, -19):
        checked_data(seed, 8192)
    print("Verified syntax, 62 small queries and two full-size generations")


if __name__ == "__main__":
    main()
