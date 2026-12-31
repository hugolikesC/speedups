"""Check the quoted expression and independently count small print runs."""

import ast
from collections import Counter
from itertools import product
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import workload


def check_source():
    tree = ast.parse(Path(workload.__file__).read_text(encoding="ascii"))
    direct, = (node for node in tree.body
               if isinstance(node, ast.FunctionDef) and node.name == "direct")
    source = workload.SOURCE
    assert source.isascii() and "\n" not in source and len(source) <= 800
    expression, = ast.parse(source).body
    assert isinstance(direct.body[-1], ast.Return)
    assert ast.dump(expression.value) == ast.dump(direct.body[-1].value)
    assert len(expression.value.args[0].generators) == 5


def check_schema(data, n):
    assert type(data) is dict
    assert set(data) == {"mailings", "catalogues", "directories", "features", "coupons"}
    for table in data.values():
        assert type(table) is tuple and len(table) == n
        sample = table if n <= 16 else (table[0], table[n // 2], table[-1])
        for row in sample:
            assert type(row) is tuple and len(row) == 4
            assert all(type(field) is int and abs(field) <= 10**6 for field in row)


def impressions(data):
    # Enumerate all small combinations in reverse order. Derive folded
    # sheet counts from dealer and offer counts independently of page fields.
    total = 0
    for coupon, feature, directory, edition, order in product(
            data["coupons"], data["features"], data["directories"],
            data["catalogues"], data["mailings"]):
        sponsor, _, offers, _ = coupon
        topic, feature_pages, advertiser, _ = feature
        locality, _, dealers, _ = directory
        family, edition_pages, subject, _ = edition
        requested, posted, reserve, district = order
        if advertiser == sponsor:
            continue
        if (family, subject, locality) != (requested, topic, district):
            continue
        sheets = edition_pages // 4 + feature_pages // 4
        sheets += 1 + (dealers - 1) // 48
        sheets += 1 + (offers - 1) // 24
        total += 4 * sheets * posted
        total += 4 * sheets * reserve
    return total


def check():
    check_source()
    trials = 0
    for seed in (-90, -1, 0, 1, 2, 5, 11, 26, 143, 10**18 + 17):
        for n in range(1, 7):
            data = workload.generate(seed, n)
            check_schema(data, n)
            assert data == workload.generate(seed, n)
            expected = impressions(data)
            result = workload.direct(data)
            assert type(result) is int and result == expected
            assert (result > 0) == (n > 1)
            trials += 1

        data = workload.generate(seed, 16)
        check_schema(data, 16)
        demand = Counter(row[0] for row in data["mailings"])
        supply = Counter(row[0] for row in data["catalogues"])
        assert any(demand[k] > 1 and supply[k] > 1 for k in demand)
    check_schema(workload.generate(33, 8192), 8192)
    print(trials, "small queries passed")


if __name__ == "__main__":
    check()
