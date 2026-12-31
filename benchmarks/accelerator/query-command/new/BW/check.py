"""Check the query against a physical tally of pans in kits and spare sets."""

import ast
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import workload


def check_expression():
    source = workload.SOURCE
    assert type(source) is str and len(source) <= 800
    assert all(" " <= c <= "~" for c in source)
    query = ast.parse(source)
    assert len(query.body) == 1 and isinstance(query.body[0], ast.Expr)
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    direct, = (node for node in module.body
               if isinstance(node, ast.FunctionDef) and node.name == "direct")
    result = direct.body[-1]
    assert isinstance(result, ast.Return)
    assert ast.dump(query.body[0].value) == ast.dump(result.value)


def check_data(seed, n):
    data = workload.generate(seed, n)
    assert type(data) is dict and set(data) == {"jobs", "colours"}
    assert data == workload.generate(seed, n)
    for table in data.values():
        assert type(table) is tuple and len(table) == n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and -1000000 <= v <= 1000000 for v in row)
    orders = Counter()
    shades = Counter()
    for code, ordered, packed, spares in data["jobs"]:
        assert 0 <= packed < ordered <= 48 and 0 <= spares <= 3
        orders[code] += 1
    for code, copies, filled, empty in data["colours"]:
        assert copies in (1, 2) and 0 < empty < filled
        shades[code] += 1
    assert orders.keys() <= shades.keys()
    assert all(min(6, n) <= count <= 24 for count in shades.values())
    if n >= 16:
        assert len(shades) >= 2
        assert any(orders[key] >= 2 and shades[key] >= 2 for key in orders)
    return data


def weigh_pans(data):
    # Assemble a list of the pans in a complete kit and in one spare set.
    kits = {}
    extras = {}
    for code, copies, full, shell in data["colours"]:
        pan = (full, shell)
        kits.setdefault(code, []).extend([pan] * copies)
        extras.setdefault(code, []).append(pan)
    gross = tare = 0
    for code, ordered, packed, spares in data["jobs"]:
        for _ in range(packed, ordered):
            for full, shell in kits[code]:
                gross += full
                tare += shell
        for _ in range(spares):
            for full, shell in extras[code]:
                gross += full
                tare += shell
    return gross - tare


def main():
    check_expression()
    example = {
        "jobs": ((7, 4, 1, 2), (8, 1, 0, 0), (8, 1, 0, 0)),
        "colours": ((7, 2, 2300, 300), (7, 1, 2200, 400), (8, 1, 2000, 250)),
    }
    assert workload.direct(example) == weigh_pans(example) == 28500
    for seed in (-31, 0, 1, 2, 19, 83217):
        for n in (1, 2, 5, 6, 11, 12, 13, 16, 19, 24, 32, 47):
            data = check_data(seed, n)
            answer = workload.direct(data)
            assert type(answer) is int and answer == weigh_pans(data), (seed, n)
    for size in (256, 8192):
        check_data(137, size)


if __name__ == "__main__":
    main()
