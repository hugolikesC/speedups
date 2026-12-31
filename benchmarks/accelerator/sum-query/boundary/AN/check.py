"""Check the fabric proof calculation against a physical cutting tally."""

import ast
from collections import Counter
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import workload


def source_check():
    text = workload.SOURCE
    assert text.isascii() and text.isprintable() and len(text) <= 800
    parsed = ast.parse(text)
    assert len(parsed.body) == 1 and isinstance(parsed.body[0], ast.Expr)
    tree = ast.parse((HERE / "workload.py").read_text(encoding="ascii"))
    direct = next(node for node in tree.body
                  if isinstance(node, ast.FunctionDef) and node.name == "direct")
    result = direct.body[-1]
    assert isinstance(result, ast.Return)
    assert ast.dump(parsed.body[0].value) == ast.dump(result.value)


def schema(data, size):
    assert type(data) is dict and set(data) == {"fabrics", "rollers"}
    for table in data.values():
        assert type(table) is tuple and len(table) == size
        indices = range(size) if size <= 32 else (0, size // 2, size - 1)
        for i in indices:
            row = table[i]
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -1000000 <= x <= 1000000 for x in row)
            assert 0 <= row[0] <= 15
            assert row[1] > 0 and row[2] >= 0 and row[3] > 0


def cutting_tally(data):
    samples = waste = 0
    for shade, pitch, rejected, runout in data["rollers"]:
        for maximum, width, wanted, leader in data["fabrics"]:
            if shade > maximum:
                continue
            waste += width * leader
            for _ in range(rejected):
                waste += pitch * width
            for _ in range(wanted):
                samples += pitch * width
            waste += runout * width
    return samples + waste


def boundary_check():
    # Five 60 mm repeats and 70 mm of end allowances at 100 mm wide.
    equal = (4, 60, 2, 20)
    lighter = (5, 60, 2, 20)
    data = {"fabrics": ((4, 100, 3, 50),), "rollers": (equal, lighter)}
    assert workload.direct(data) == cutting_tally(data) == 37000
    data["rollers"] = (lighter, equal, equal)
    assert workload.direct(data) == cutting_tally(data) == 74000
    data["rollers"] = (lighter,)
    assert workload.direct(data) == cutting_tally(data) == 0


def main():
    source_check()
    boundary_check()
    for seed in (-111, -1, 0, 1, 2, 17, 57, 10303, 824659):
        for n in (1, 2, 3, 5, 8, 11, 12, 13, 16, 25):
            data = workload.generate(seed, n)
            schema(data, n)
            assert data == workload.generate(seed, n)
            area = workload.direct(data)
            assert type(area) is int and area > 0
            assert area == cutting_tally(data), (seed, n)
            if n >= 16:
                limits = Counter(x[0] for x in data["fabrics"])
                shades = Counter(x[0] for x in data["rollers"])
                assert any(limits[k] >= 2 and shades[k] >= 2 for k in limits)
                options = [sum(freq for code, freq in shades.items() if code <= limit)
                           for limit in limits]
                assert min(options) < max(options)
    for n in (127, 1024, 8192):
        schema(workload.generate(1007, n), n)


if __name__ == "__main__":
    main()
