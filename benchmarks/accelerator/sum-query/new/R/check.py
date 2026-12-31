"""Check the expression, generated catalogues and small basket totals."""

import ast
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import workload


def arithmetic(node):
    """Count nodes, depth and terms after distribution."""
    if isinstance(node, ast.Subscript):
        assert node.value.id in ("book", "basket", "pack")
        assert type(node.slice.value) is int and 0 <= node.slice.value <= 3
        return 1, 1, 1
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and abs(node.value) <= 1_000_000
        return 1, 1, 1
    assert isinstance(node, ast.BinOp)
    assert type(node.op) in (ast.Add, ast.Sub, ast.Mult)
    left, dl, tl = arithmetic(node.left)
    right, dr, tr = arithmetic(node.right)
    terms = tl * tr if isinstance(node.op, ast.Mult) else tl + tr
    return 1 + left + right, 1 + max(dl, dr), terms


def check_source():
    source = workload.SOURCE
    assert type(source) is str and len(source) <= 800 and source.splitlines() == [source]
    tree = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    declaration = next(stmt for stmt in tree.body if isinstance(stmt, ast.Assign))
    assert declaration.targets[0].id == "SOURCE" and declaration.value.value == source
    fn = next(stmt for stmt in tree.body if isinstance(stmt, ast.FunctionDef) and stmt.name == "direct")
    expression, = ast.parse(source).body
    call = expression.value
    assert isinstance(fn.body[-1], ast.Return) and ast.dump(call) == ast.dump(fn.body[-1].value)
    assert call.func.id == "sum" and not call.keywords
    gen, = call.args
    assert isinstance(gen, ast.GeneratorExp)
    assert [(g.target.id, g.iter.id, len(g.ifs)) for g in gen.generators] == [
        ("book", "books", 0), ("basket", "baskets", 1), ("pack", "packs", 1)
    ]
    assert [ast.unparse(g.ifs[0]) for g in gen.generators[1:]] == [
        "basket[0] > book[0]", "pack[0] <= basket[1]"
    ]
    nodes, depth, terms = arithmetic(gen.elt)
    assert nodes <= 64 and depth <= 16 and terms == 7


def catalogue(seed, n):
    data = workload.generate(seed, n)
    assert data == workload.generate(seed, n)
    assert type(data) is dict and set(data) == {"books", "baskets", "packs"}
    assert len(data["books"]) == n
    for table in data.values():
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    return data


def weigh(data):
    """Pack the stationery first and weigh each component in milligrams."""
    total = 0
    for depth, pocket, empty, rate in data["baskets"]:
        for width, pads, grams, band in data["packs"]:
            if width > pocket:
                continue
            base = empty * 1000 + band * 1000 + pads * (grams * 1000)
            for thickness, leaves, paper, binding in data["books"]:
                space = depth - thickness
                if space < 1:
                    continue
                book_mass = paper * leaves + 1000 * binding
                total += base + book_mass + rate * space
    return total


def main():
    check_source()
    for seed in (-7, 0, 1, 19, 491):
        for n in (*range(1, 11), 16):
            data = catalogue(seed, n)
            got = workload.direct(data)
            assert type(got) is int and got == weigh(data) and got > 0
            if n == 16:
                thickest = max(book[0] for book in data["books"])
                widest = max(pack[0] for pack in data["packs"])
                assert sum(d > thickest and w >= widest for d, w, _, _ in data["baskets"]) >= 2

    # Exactly one millimetre of filler is sufficient. Exact pocket width fits.
    sample = {"books": ((20, 100, 2000, 40), (21, 100, 2000, 40)),
              "baskets": ((21, 90, 250, 600),),
              "packs": ((90, 2, 30, 5), (91, 2, 30, 5))}
    assert workload.direct(sample) == weigh(sample) == 555600
    sample["baskets"] *= 2
    assert workload.direct(sample) == weigh(sample) == 1111200
    sample["books"] = sample["books"][1:]
    assert workload.direct(sample) == weigh(sample) == 0

    catalogue(37, 8192)  # Generation and schema only.
    print("OK")


if __name__ == "__main__":
    main()
