"""Check the literal comprehension against the geometry of four border strips."""

import ast
from collections import Counter
from itertools import product
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import SOURCE, direct, generate


def check_syntax():
    assert SOURCE.isascii() and "\n" not in SOURCE and len(SOURCE) <= 800
    module = ast.parse((HERE / "workload.py").read_text(encoding="ascii"))
    fn = next(node for node in module.body if isinstance(node, ast.FunctionDef)
              and node.name == "direct")
    result = fn.body[-1]
    assert isinstance(result, ast.Return)
    body = ast.parse(SOURCE).body[0].value
    assert ast.dump(body) == ast.dump(result.value)
    assert body.func.id == "sum" and len(body.args) == 1
    query = body.args[0]
    assert isinstance(query, ast.GeneratorExp) and len(query.generators) == 5
    assert len(list(ast.walk(query.elt))) <= 64
    assert all(len(g.ifs) == 1 for g in query.generators[1:])


def check_schema(data, n):
    assert type(data) is dict and set(data) == {"jobs", "photos", "guides", "crops", "stocks"}
    for table in data.values():
        assert type(table) is tuple and len(table) == n
        sample = (table[0], table[n // 2], table[-1]) if n == 8192 else table
        for row in sample:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and -1_000_000 <= v <= 1_000_000 for v in row)
        if n != 8192:
            assert {r[0] for r in table} == set(range(1, n + 1))


def strip_count(data):
    total = 0
    for paper, profile, limits, image, request in product(
        data["stocks"], data["crops"], data["guides"], data["photos"], data["jobs"]
    ):
        if profile[2] != paper[1] or request[1] != image[1] or image[0] != limits[0]:
            continue
        inset = profile[1]
        if inset > limits[1] or inset > limits[2]:
            continue
        # Include the corners in the top and bottom strips only.
        edges = 2 * inset * image[2]
        sides = 2 * inset * (image[3] - 2 * inset)
        total += request[2] * paper[3] * (edges + sides)
    return total


def compare(data):
    expected = strip_count(data)
    answer = direct(data)
    assert type(answer) is int and answer == expected
    return answer


def check_boundary():
    for horizontal, vertical in ((3, 6), (6, 3), (3, 3)):
        for inset, expected in ((0, 0), (2, 1584), (3, 2304), (4, 0)):
            data = {
                "jobs": ((1, 7, 2, 1),),
                "photos": ((11, 7, 40, 30),),
                "guides": ((11, horizontal, vertical, 3),),
                "crops": ((1, inset, 8, 4),),
                "stocks": ((1, 8, 220, 3),),
            }
            assert compare(data) == expected


def main():
    check_syntax()
    check_boundary()
    cases = 0
    for seed in (-41, -1, 0, 1, 5, 28, 133, 902, 10**15):
        for n in range(1, 7):
            data = generate(seed, n)
            check_schema(data, n)
            assert data == generate(seed, n)
            assert all(min(x, y) == margin for _, x, y, margin in data["guides"])
            assert compare(data) > 0
            cases += 1

        data = generate(seed, 16)
        check_schema(data, 16)
        for a, b, col in (("jobs", "photos", 1), ("crops", "stocks", 2)):
            left = Counter(row[col] for row in data[a])
            right = Counter(row[1] for row in data[b])
            assert any(left[k] >= 2 and right[k] >= 2 for k in left)

    check_schema(generate(337, 8192), 8192)
    print(f"Passed {cases} generated queries, 12 boundary cases and generation checks.")


if __name__ == "__main__":
    main()
