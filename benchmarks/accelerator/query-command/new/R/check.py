"""Check the written query against a physical shelf layout on tiny inputs."""

import ast
from itertools import product
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from workload import SOURCE, direct, generate


def check_source():
    assert type(SOURCE) is str and 1 <= len(SOURCE) <= 800
    assert SOURCE.isascii() and SOURCE.isprintable()
    text = ast.parse(SOURCE)
    assert len(text.body) == 1 and isinstance(text.body[0], ast.Expr)
    expression = text.body[0].value
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    function, = (f for f in module.body if isinstance(f, ast.FunctionDef) and f.name == "direct")
    returned, = (f for f in function.body if isinstance(f, ast.Return))
    assert ast.dump(expression) == ast.dump(returned.value)
    assert isinstance(expression, ast.Call) and expression.func.id == "sum"
    generator, = expression.args
    assert isinstance(generator, ast.GeneratorExp)
    assert [g.iter.id for g in generator.generators] == ["lots", "tins", "kits", "stays"]
    assert all(not g.ifs and not g.is_async for g in generator.generators)


def schema(data, n):
    assert type(data) is dict and set(data) == {"lots", "tins", "kits", "stays"}
    positions = range(n) if n <= 32 else (0, n // 2, n - 1)
    for table in data.values():
        assert type(table) is tuple and len(table) == n
        for i in positions:
            row = table[i]
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -1000000 <= x <= 1000000 for x in row)
            assert row[0] == i + 1
    for i in positions:
        assert data["lots"][i][1] >= 1
        assert min(data["tins"][i][1:]) > 0
        assert min(data["kits"][i][1:]) > 0
        assert data["stays"][i][2] > data["stays"][i][1]


def walk_shelves(data):
    total = 0
    for lot, tin, kit, stay in product(data["lots"], data["tins"], data["kits"], data["stays"]):
        position = kit[2]
        for reel in range(lot[1]):
            if reel:
                position += kit[1]
            position += tin[1]
            position += tin[2]
        position += kit[3]
        # Subtract occupied shelf time before the arrival date.
        total += position * stay[2]
        total -= position * stay[1]
    return total


def main():
    check_source()
    one = {
        "lots": ((1, 1, 8, 6),),
        "tins": ((1, 26, 2, 210),),
        "kits": ((1, 4, 8, 10),),
        "stays": ((1, 700, 701, 3),),
    }
    assert direct(one) == 46
    assert direct({key: rows * 2 for key, rows in one.items()}) == 16 * 46
    for seed in (-115, -3, -1, 0, 1, 3, 6, 18, 247, 500, 9983, 2**65):
        for n in range(1, 6):
            data = generate(seed, n)
            schema(data, n)
            assert data == generate(seed, n)
            answer = direct(data)
            assert type(answer) is int and answer == walk_shelves(data)
    for n in (16, 127, 1024, 8192):
        schema(generate(47, n), n)
    print("OK")


if __name__ == "__main__":
    main()
