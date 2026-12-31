"""Check the static comprehension and simulate small sample runs."""

import ast
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import SOURCE, direct, generate


def check_syntax():
    assert SOURCE.isascii() and SOURCE.isprintable() and len(SOURCE) <= 800
    query, = ast.parse(SOURCE).body
    assert isinstance(query, ast.Expr)
    source = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    function, = (node for node in source.body
                 if isinstance(node, ast.FunctionDef) and node.name == "direct")
    result, = (node for node in function.body if isinstance(node, ast.Return))
    assert ast.dump(result.value) == ast.dump(query.value)


def check_tables(seed, n):
    data = generate(seed, n)
    assert type(data) is dict and set(data) == {"fronts", "shades"}
    assert data == generate(seed, n)
    for table in data.values():
        assert type(table) is tuple and len(table) == n
        for index, row in enumerate(table, 1):
            assert type(row) is tuple and len(row) == 4 and row[0] == index
            assert all(type(x) is int and -1000000 <= x <= 1000000 for x in row)
    for i, (_, threshold, area, copies) in enumerate(data["fronts"]):
        assert 92 <= threshold <= 99 and 50 <= area <= 300 and 2 <= copies <= 5
        if i % 2:
            assert data["fronts"][i-1][2:] == (area, copies)
    for _, opacity, rate, residue in data["shades"]:
        assert 91 <= opacity <= 99 and 9 <= rate <= 17 and 300 <= residue <= 900
    return data


def simulate(data):
    assert max(map(len, data.values())) <= 20
    total = 0
    per_front = [0] * len(data["fronts"])
    per_shade = [0] * len(data["shades"])
    for j, (_, opacity, rate, residue) in enumerate(data["shades"]):
        for i, (_, minimum, area, copies) in enumerate(data["fronts"]):
            if minimum > opacity:
                continue
            per_front[i] += 1
            per_shade[j] += 1
            total += residue
            for _ in range(copies):
                total += rate * area
    if len(per_front) >= 2:
        assert max(per_front) > 0
    if len(per_front) >= 16:
        assert min(max(per_front), max(per_shade)) >= 8
        assert min(per_front) < len(per_shade)
    answer = direct(data)
    assert type(answer) is int and answer == total
    return answer


def main():
    check_syntax()
    example = {"fronts": ((1, 96, 100, 2), (2, 98, 100, 2)),
               "shades": ((1, 96, 10, 450), (2, 98, 15, 600))}
    assert simulate(example) == 2450 + 3600 + 3600
    assert generate(1, 16) != generate(2, 16)
    for seed in range(13):
        for size in (1, 2, 3, 4, 5, 7, 8, 11, 16, 19):
            simulate(check_tables(seed, size))
    for size in (127, 511, 8192):
        check_tables(41, size)


if __name__ == "__main__":
    main()
