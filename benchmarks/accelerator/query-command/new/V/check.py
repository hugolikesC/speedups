"""Check the expression and reconstruct small bills one printed side at a time."""

import ast
from collections import Counter
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import workload


def check_source():
    source = workload.SOURCE
    assert type(source) is str and source.isascii() and len(source) <= 800
    assert source.isprintable() and source == source.strip()
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    direct = next(
        node for node in module.body
        if isinstance(node, ast.FunctionDef) and node.name == "direct"
    )
    result = direct.body[-1]
    assert isinstance(result, ast.Return)
    tree = ast.parse(source, mode="eval")
    assert ast.dump(result.value) == ast.dump(tree.body)


def check_schema(data, n, sample=False):
    assert type(data) is dict and set(data) == {"stands", "scores"}
    for table in data.values():
        assert type(table) is tuple and len(table) == n
        rows = (table[0], table[n // 2], table[-1]) if sample else table
        for row in rows:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and -1000000 <= v <= 1000000 for v in row)


def itemized_bill(data):
    cents = 0
    for black, colour, packet, fee in data["scores"]:
        for requested, copies, black_rate, colour_rate in data["stands"]:
            if requested != packet:
                continue
            for _ in range(copies):
                cents += fee
                for _ in range(black):
                    cents += black_rate
                for _ in range(colour):
                    cents += colour_rate
    return cents


def main():
    check_source()
    # Two identical orders cost 78 cents each. The last costs 24 cents.
    example = {
        "stands": ((1, 1, 4, 19), (1, 1, 4, 19), (4, 2, 6, 22)),
        "scores": ((3, 1, 1, 0), (8, 0, 1, 15), (2, 0, 4, 0)),
    }
    assert workload.direct(example) == itemized_bill(example) == 180
    for seed in (-1379, 0, 294731):
        for n in range(1, 25):
            data = workload.generate(seed, n)
            check_schema(data, n)
            assert data == workload.generate(seed, n)
            orders = Counter(row[0] for row in data["stands"])
            pieces = Counter(row[2] for row in data["scores"])
            assert orders.keys() == pieces.keys()
            assert all(row[1] in (1, 2) for row in data["stands"])
            for black, colour, packet, fee in data["scores"]:
                assert black >= 1 and colour in (0, 1)
                assert fee == (0 if black + colour < 8 else 15)
                assert pieces[packet] >= min(n, 2)
            if n >= 16:
                assert any(orders[k] >= 2 and pieces[k] >= 2 for k in orders)
            answer = workload.direct(data)
            assert type(answer) is int and answer == itemized_bill(data), (seed, n)

    # Check only generation and the shapes of selected rows at larger sizes.
    for n in (257, 8192):
        check_schema(workload.generate(8163, n), n, sample=True)


if __name__ == "__main__":
    main()
