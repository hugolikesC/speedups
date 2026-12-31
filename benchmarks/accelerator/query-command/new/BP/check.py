"""Small source, schema and catalogue accounting checks."""

import ast
import inspect
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import SOURCE, direct, generate


TABLES = ("editions", "dealers", "colours", "sizes")


def check_source():
    assert len(SOURCE) <= 800 and all(32 <= ord(ch) <= 126 for ch in SOURCE)
    lines = ast.parse(SOURCE).body
    assert len(lines) == 1 and isinstance(lines[0], ast.Expr)
    query = lines[0].value
    fn = ast.parse(inspect.getsource(direct)).body[0]
    assert isinstance(fn.body[-1], ast.Return)
    assert ast.dump(query) == ast.dump(fn.body[-1].value)
    assert isinstance(query, ast.Call) and query.func.id == "sum"
    assert len(query.args) == 1 and isinstance(query.args[0], ast.GeneratorExp)
    clauses = query.args[0].generators
    assert tuple(clause.iter.id for clause in clauses) == TABLES
    assert [len(clause.ifs) for clause in clauses] == [0, 1, 1, 1]


def check_tables(data, n):
    assert type(data) is dict and set(data) == set(TABLES)
    for name in TABLES:
        rows = data[name]
        assert type(rows) is tuple and len(rows) == n
        indices = range(n) if n <= 16 else (0, n // 3, n // 2, n - 1)
        for i in indices:
            row = rows[i]
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -1000000 <= x <= 1000000 for x in row)


def invoice(data):
    # Build a separate manifest for each issue, then charge both device fleets.
    billed = 0
    for district, cutoff, caption, _ in data["editions"]:
        swatches = diagrams = cards = 0
        for family, _, _, diagram in data["sizes"]:
            for series, _, launch, swatch in data["colours"]:
                if series != family or launch >= cutoff:
                    continue
                cards += 1
                diagrams += diagram
                swatches += swatch
        package = cards * caption + diagrams + swatches
        for region, _, floor, workshop in data["dealers"]:
            if region == district:
                billed += package * floor
                billed += package * workshop
    return billed


def check_cutoff():
    data = {
        "editions": ((5, 30, 100, 1), (5, 60, 120, 2)),
        "dealers": ((5, 10, 2, 1), (6, 11, 4, 0)),
        "colours": ((1, 8, 30, 2000), (1, 4, 60, 3400)),
        "sizes": ((1, 584, 50, 500), (1, 622, 50, 600)),
    }
    # Only the first shade in the second issue. Two cards on three tablets.
    assert direct(data) == invoice(data) == 16020
    data["colours"] = ((1, 8, 60, 2000), (1, 4, 61, 3400))
    assert direct(data) == invoice(data) == 0


def main():
    check_source()
    check_cutoff()
    for seed in (-19, 0, 1, 2, 23, 101, 2718, 9876543210):
        for n in (1, 2, 3, 4, 5, 7, 8, 11, 16):
            data = generate(seed, n)
            check_tables(data, n)
            assert data == generate(seed, n)
            answer = direct(data)
            assert type(answer) is int and answer == invoice(data) and answer > 0
            if n == 16:
                for rows in data.values():
                    assert sum(row[0] == 0 for row in rows) >= 2
    assert generate(1, 16) != generate(2, 16)
    for n in (17, 125, 1024, 8192):
        check_tables(generate(73, n), n)


if __name__ == "__main__":
    main()
