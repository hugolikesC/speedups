"""Validate the query, input contracts and individual quote arithmetic."""

import ast
from collections import Counter
from itertools import product
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import SOURCE, direct, generate


TABLES = ("trips", "racks", "trailers", "vans", "crews")


def shape(node):
    if isinstance(node, ast.Subscript):
        assert isinstance(node.value, ast.Name) and node.slice.value in range(4)
        return 1, 1, 1
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Mult, ast.Add, ast.Sub))
    a, b, c = shape(node.left)
    d, e, f = shape(node.right)
    return a + d + 1, max(b, e) + 1, c * f if isinstance(node.op, ast.Mult) else c + f


def syntax():
    assert len(SOURCE) <= 800 and SOURCE.splitlines() == [SOURCE] and "\n" not in SOURCE
    source = ast.parse(SOURCE)
    assert len(source.body) == 1
    query = source.body[0].value
    tree = ast.parse(Path(__file__).with_name("workload.py").read_text(encoding="utf-8"))
    fn, = (x for x in tree.body if isinstance(x, ast.FunctionDef) and x.name == "direct")
    assert ast.dump(fn.body[-1].value) == ast.dump(query)
    assert query.func.id == "sum" and not query.keywords
    gen, = query.args
    assert isinstance(gen, ast.GeneratorExp)
    assert tuple(g.iter.id for g in gen.generators) == TABLES
    assert [len(g.ifs) for g in gen.generators] == [0, 1, 1, 1, 1]
    nodes, depth, terms = shape(gen.elt)
    assert nodes <= 64 and depth <= 16 and terms <= 12


def sample(seed, n):
    data = generate(seed, n)
    assert type(data) is dict and set(data) == set(TABLES)
    assert data == generate(seed, n)
    for table in data.values():
        assert type(table) is tuple and len(table) == n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    return data


def invoices(data):
    # Reconstruct each supplier's bill separately in a different join order.
    total = count = 0
    for crew, van, trailer, rack, trip in product(*(data[k] for k in reversed(TABLES))):
        site, detour, callout, handling = crew
        coupling, rental, driver, fuel = van
        rails, tongue, hire, tyres = trailer
        places, mount, frame, straps = rack
        boats, route, landing, fare = trip
        if (mount, tongue, landing) != (rails, coupling, site) or boats > places:
            continue
        distance = route + detour
        bills = (callout + boats * handling, rental + driver + distance * fuel,
                 hire + tyres * distance, frame + straps * boats)
        total += fare - sum(bills)
        count += 1
    return total, count


def boundaries():
    data = dict(zip(TABLES, (((4, 20, 7, 25000),), ((4, 9, 700, 50),),
                             ((9, 3, 2000, 10),), ((3, 4000, 5000, 30),),
                             ((7, 5, 1500, 200),))))
    assert direct(data) == 9800
    data["racks"] = ((3, 9, 700, 50),)
    assert direct(data) == 0
    data["racks"] = ((5, 9, 700, 50),) * 2
    data["trips"] = ((4, 20, 7, 15000),)
    assert direct(data) == -400
    data["crews"] = ((8, 5, 1500, 200),)
    assert direct(data) == 0


if __name__ == "__main__":
    syntax()
    boundaries()
    for seed in range(-6, 6):
        for n in range(1, 6):
            data = sample(seed, n)
            expected, matches = invoices(data)
            actual = direct(data)
            assert matches >= n
            assert type(actual) is int and actual == expected
    for seed in (0, -21, 475):
        data = sample(seed, 16)
        for a, x, b, y in (("racks", 1, "trailers", 0),
                           ("trailers", 1, "vans", 0), ("trips", 2, "crews", 0)):
            left = Counter(row[x] for row in data[a])
            right = Counter(row[y] for row in data[b])
            assert any(left[k] >= 2 and right[k] >= 2 for k in left)
    sample(419, 8192)
