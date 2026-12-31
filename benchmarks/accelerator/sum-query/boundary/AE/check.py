"""Validate source identity and itemized conversion invoices."""

import ast
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import SOURCE, direct, generate


def check_source():
    assert SOURCE.isascii() and SOURCE.isprintable() and len(SOURCE) <= 800
    tree = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    function, = (node for node in tree.body
                 if isinstance(node, ast.FunctionDef) and node.name == "direct")
    result = function.body[-1]
    assert isinstance(result, ast.Return)
    assert ast.dump(result.value) == ast.dump(ast.parse(SOURCE, mode="eval").body)


def schema(data, n):
    assert type(data) is dict and data.keys() == {"shelves", "labels"}
    for rows in data.values():
        assert type(rows) is tuple and len(rows) == n
        assert set(range(min(n, 3))) <= {row[0] for row in rows}
        for row in rows:
            assert type(row) is tuple and len(row) == 4
            assert all(type(field) is int and abs(field) <= 1000000 for field in row)
            assert row[0] in range(4)
    for _, narrow, wide, removal in data["shelves"]:
        assert 0 <= wide <= narrow and 5 <= narrow + wide <= 24 and removal > 0
    for _, narrow, wide, rail in data["labels"]:
        assert 0 < narrow < wide and rail > 0


def itemized(data):
    invoices = []
    for profile, small_fee, large_fee, rail in data["labels"]:
        charges = []
        for old, small, large, removal in data["shelves"]:
            if profile == old:
                continue
            charges.extend((rail, removal))
            charges.extend([small_fee] * small)
            charges.extend([large_fee] * large)
        invoices.append(sum(charges))
    return sum(invoices)


def check():
    check_source()
    pair = {"shelves": ((0, 2, 1, 100), (1, 3, 0, 90)),
            "labels": ((0, 5, 8, 20), (2, 7, 11, 30))}
    assert direct(pair) == itemized(pair) == 125 + 155 + 141
    for seed in range(-4, 8):
        for n in (1, 2, 3, 4, 5, 8, 11, 16, 23):
            data = generate(seed, n)
            schema(data, n)
            assert data == generate(seed, n)
            result = direct(data)
            assert type(result) is int and result == itemized(data)
            assert (result > 0) == (n > 1)
            if n >= 16:
                for table in data.values():
                    assert len({r[0] for r in table}) < n
                for left, right in (("shelves", "labels"), ("labels", "shelves")):
                    for row in data[left]:
                        matches = sum(row[0] != other[0] for other in data[right])
                        assert 2 <= matches <= n
    assert generate(41, 16) != generate(42, 16)
    schema(generate(817, 8192), 8192)
    print("Passed source identity, hand invoice, 108 small trials and full-size generation.")


if __name__ == "__main__":
    check()
