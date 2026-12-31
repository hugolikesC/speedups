"""Check the query text and independently itemize rental charges."""

import ast
import builtins
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import workload


def shape(node):
    if isinstance(node, ast.Subscript):
        assert node.value.id in ("request", "offer")
        assert type(node.slice.value) is int and 0 <= node.slice.value <= 3
        return 1, 1, 1
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Mult))
    nl, dl, tl = shape(node.left)
    nr, dr, tr = shape(node.right)
    return 1 + nl + nr, 1 + max(dl, dr), tl * tr if isinstance(node.op, ast.Mult) else tl + tr


def check_source():
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    declaration = next(s for s in module.body if isinstance(s, ast.Assign))
    assert declaration.targets[0].id == "SOURCE"
    assert isinstance(declaration.value, ast.Constant)
    source = workload.SOURCE
    assert declaration.value.value == source
    assert source.isascii() and source.isprintable() and len(source) <= 800
    query = ast.parse(source, mode="eval").body
    direct = next(s for s in module.body if isinstance(s, ast.FunctionDef) and s.name == "direct")
    assert isinstance(direct.body[-1], ast.Return)
    assert ast.dump(query) == ast.dump(direct.body[-1].value)
    assert query.func.id == "sum" and len(query.args) == 1 and not query.keywords
    gen = query.args[0]
    assert isinstance(gen, ast.GeneratorExp)
    left, right = gen.generators
    names = (left.target.id, left.iter.id, right.target.id, right.iter.id)
    assert names == ("request", "requests", "offer", "offers")
    assert all(not hasattr(builtins, name) for name in names)
    assert not left.ifs and len(right.ifs) == 1
    test = right.ifs[0]
    assert len(test.ops) == 1 and isinstance(test.ops[0], ast.NotEq)
    assert test.left.value.id == "offer" and test.left.slice.value == 0
    assert test.comparators[0].value.id == "request" and test.comparators[0].slice.value == 0
    nodes, depth, terms = shape(gen.elt)
    assert nodes <= 64 and depth <= 16 and terms == 5


def schema(data, n, positions):
    assert type(data) is dict and set(data) == {"requests", "offers"}
    for table in data.values():
        assert type(table) is tuple and len(table) == n
        for i in positions:
            row = table[i]
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and 0 <= x <= 1000000 for x in row)
            assert 1 <= row[0] <= 8
    for i in positions:
        _, readers, spare, weeks = data["requests"][i]
        assert 5 <= readers <= 23 and spare <= 2 and 3 <= weeks <= 8
        assert min(data["offers"][i][1:]) > 0


def invoices(data):
    charges = 0
    for supplier, freight, handling, rent in data["offers"]:
        for home, readers, spares, weeks in data["requests"]:
            if home == supplier:
                continue
            charges += freight
            for quantity in (readers, spares):
                charges += quantity * handling
                for _ in range(weeks):
                    charges += quantity * rent
    return charges


def main():
    check_source()
    for seed in (-37, 0, 1, 14, 418, 9907, 100321, 2**40 + 25):
        for n in (1, 2, 3, 4, 6, 7, 8, 9, 13, 16):
            data = workload.generate(seed, n)
            schema(data, n, range(n))
            assert data == workload.generate(seed, n)
            result = workload.direct(data)
            assert type(result) is int and result == invoices(data)
            assert result == 0 if n == 1 else result > 0
            if n == 16:
                for a, b in (("requests", "offers"), ("offers", "requests")):
                    for row in data[a]:
                        assert sum(other[0] != row[0] for other in data[b]) >= 2

    pair = {"requests": ((1, 9, 1, 4), (2, 6, 0, 3)),
            "offers": ((1, 800, 25, 30), (2, 600, 50, 20))}
    assert workload.direct(pair) == 1900 + 1490
    assert workload.direct({k: v*2 for k, v in pair.items()}) == 4 * 3390
    assert workload.generate(1, 16) != workload.generate(2, 16)
    for n in (257, 8192):
        schema(workload.generate(91, n), n, (0, 1, n//2, n-2, n-1))
    print("OK")


if __name__ == "__main__":
    main()
