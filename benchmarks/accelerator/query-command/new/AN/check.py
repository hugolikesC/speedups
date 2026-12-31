"""Small independent checks for the folding carton calculation."""

import ast
from collections import Counter
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import workload


def check_source():
    source = workload.SOURCE
    assert source.isascii() and len(source) <= 800
    assert all(32 <= ord(ch) <= 126 for ch in source)
    parsed = ast.parse(source)
    assert len(parsed.body) == 1 and isinstance(parsed.body[0], ast.Expr)
    program = ast.parse((HERE / "workload.py").read_text(encoding="ascii"))
    functions = [
        node for node in program.body
        if isinstance(node, ast.FunctionDef) and node.name == "direct"
    ]
    assert len(functions) == 1
    statement = functions[0].body[-1]
    assert isinstance(statement, ast.Return)
    assert ast.dump(parsed.body[0].value) == ast.dump(statement.value)


def check_shape(data, n):
    assert type(data) is dict and set(data) == {"batches", "seams", "setups"}
    for rows in data.values():
        assert type(rows) is tuple and len(rows) == n
        indices = range(n) if n <= 32 else (0, n // 2, n - 1)
        for i in indices:
            row = rows[i]
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and -1000000 <= v <= 1000000 for v in row)


def trial_sheet(data):
    # Record total glued length per carton and count heads to prime.
    lengths = {}
    heads = Counter()
    for design, span, start, end in data["seams"]:
        assert span > start + end
        lengths[design] = lengths.get(design, 0) + span - (start + end)
        heads[design] += 1

    total = 0
    for capacity, startup, rate, prime in data["setups"]:
        for design, width, retained, tested in data["batches"]:
            if width > capacity:
                continue
            total += heads[design] * prime
            dose = lengths[design] * rate
            for quantity in (startup, retained, tested):
                total += quantity * dose
    return total


def check_example():
    # Five blanks each receive 70 mm at 2 mg/mm. Both heads need
    # 50 mg to prime. The second profile misses the width by one mm.
    exact = (400, 1, 2, 50)
    narrow = (399, 1, 2, 50)
    data = {
        "batches": ((23, 400, 3, 1),),
        "seams": ((23, 50, 2, 3), (23, 30, 3, 2), (24, 40, 3, 4)),
        "setups": (exact, narrow),
    }
    assert workload.direct(data) == trial_sheet(data) == 800
    data["setups"] = (exact, narrow, exact)
    assert workload.direct(data) == trial_sheet(data) == 1600
    data["setups"] = (narrow,)
    assert workload.direct(data) == trial_sheet(data) == 0


def main():
    check_source()
    check_example()
    for seed in (-10001, -1, 0, 1, 2, 7, 981, 104729):
        for n in (1, 2, 3, 4, 6, 8, 11, 16, 23):
            data = workload.generate(seed, n)
            check_shape(data, n)
            assert data == workload.generate(seed, n)
            result = workload.direct(data)
            assert type(result) is int and result > 0
            assert result == trial_sheet(data), (seed, n)
            if n >= 16:
                batches = Counter(row[0] for row in data["batches"])
                seams = Counter(row[0] for row in data["seams"])
                assert any(batches[key] > 1 and seams[key] > 1 for key in batches)
    for n in (127, 512, 2049, 8192):
        check_shape(workload.generate(37, n), n)


if __name__ == "__main__":
    main()
