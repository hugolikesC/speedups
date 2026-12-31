"""Check the expression and reconstruct tiny catalogue exports independently."""

import ast
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from workload import SOURCE, direct, generate


def check_formula():
    assert type(SOURCE) is str and len(SOURCE) <= 800 and SOURCE.isascii()
    assert "\n" not in SOURCE and "\r" not in SOURCE
    statements = ast.parse(SOURCE).body
    assert len(statements) == 1 and isinstance(statements[0], ast.Expr)
    formula = statements[0].value
    assert isinstance(formula, ast.Call) and formula.func.id == "sum"
    assert len(formula.args) == 1 and isinstance(formula.args[0], ast.GeneratorExp)
    clauses = formula.args[0].generators
    assert [g.iter.id for g in clauses] == ["fixtures", "shades", "finishes", "scenes"]
    assert [len(g.ifs) for g in clauses] == [0, 1, 1, 1]
    assert [type(g.ifs[0].ops[0]) for g in clauses[1:]] == [ast.Eq, ast.Eq, ast.LtE]

    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    fn, = (f for f in module.body if isinstance(f, ast.FunctionDef) and f.name == "direct")
    returned, = (node.value for node in fn.body if isinstance(node, ast.Return))
    assert ast.dump(formula) == ast.dump(returned)


def check_data(data, n):
    assert type(data) is dict and set(data) == {"fixtures", "shades", "finishes", "scenes"}
    assert len(data["shades"]) == n
    for table in data.values():
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and 0 <= x <= 1_000_000 for x in row)
    fixtures = Counter(row[0] for row in data["fixtures"])
    shades = Counter(row[0] for row in data["shades"])
    assert fixtures.keys() == shades.keys()
    if n >= 16:
        assert any(fixtures[k] >= 2 and shades[k] >= 2 for k in fixtures)
    assert {row[1] for row in data["fixtures"]} == {row[0] for row in data["finishes"]}
    assert max(s[0] for s in data["scenes"]) >= max(s[1] for s in data["shades"])


def package_bytes(data):
    """Build an asset manifest for each body and finish, then attach previews."""
    maps = defaultdict(list)
    for family, colour, normal, roughness in data["finishes"]:
        maps[family].append((colour, normal, roughness))
    manifests = defaultdict(list)
    for fitting, family, mesh, texture in data["fixtures"]:
        for material in maps[family]:
            manifests[fitting].append((mesh, texture) + material)
    total = 0
    for limit, views, width, height in data["scenes"]:
        images = (width * height * 4,) * views
        for fitting, diameter, shell, fabric in data["shades"]:
            if diameter > limit:
                continue
            for assets in manifests[fitting]:
                total += sum(assets + (shell, fabric) + images)
    return total


def main():
    check_formula()
    for seed in (-31, 0, 1, 5, 47, 2**41 + 39):
        for n in (1, 2, 3, 4, 8, 9, 12, 13, 16, 19):
            data = generate(seed, n)
            assert data == generate(seed, n)
            check_data(data, n)
            assert direct(data) == package_bytes(data) > 0

    # One exact fit and two bodies with different finish families.
    case = {
        "fixtures": ((7, 20, 10, 20), (7, 21, 30, 40), (8, 20, 100, 100)),
        "shades": ((7, 300, 1, 2), (7, 301, 100, 200)),
        "finishes": ((20, 3, 4, 5), (21, 6, 7, 8)),
        "scenes": ((300, 2, 3, 5),),
    }
    assert direct(case) == package_bytes(case) == 165 + 214
    case["shades"] *= 2
    assert direct(case) == package_bytes(case) == 758
    case["scenes"] = ((299, 2, 3, 5),)
    assert direct(case) == package_bytes(case) == 0

    check_data(generate(773, 8192), 8192)


if __name__ == "__main__":
    main()
