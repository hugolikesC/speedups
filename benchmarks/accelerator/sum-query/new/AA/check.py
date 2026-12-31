"""Small structural and accounting checks for the cable survey."""

import ast
import inspect
import sys
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import SOURCE, direct, generate


NAMES = ("reels", "trays", "detours", "finishes")
ROWS = ("reel", "tray", "detour", "finish")


def shape(node):
    """Count arithmetic nodes, levels and terms after distribution."""
    if isinstance(node, ast.Subscript):
        assert isinstance(node.value, ast.Name) and node.value.id in ROWS
        assert isinstance(node.slice, ast.Constant)
        assert type(node.slice.value) is int and 0 <= node.slice.value <= 3
        return 1, 1, 1
    assert isinstance(node, ast.BinOp)
    assert isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    a, b, c = shape(node.left)
    d, e, f = shape(node.right)
    return a + d + 1, max(b, e) + 1, c * f if isinstance(node.op, ast.Mult) else c + f


def check_source():
    assert type(SOURCE) is str and len(SOURCE) <= 800 and SOURCE.splitlines() == [SOURCE]
    call = ast.parse(SOURCE, mode="eval").body
    returned = ast.parse(inspect.getsource(direct)).body[0].body[-1]
    assert isinstance(returned, ast.Return)
    assert ast.dump(call) == ast.dump(returned.value)
    assert isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
    assert call.func.id == "sum" and len(call.args) == 1 and not call.keywords
    gen = call.args[0]
    assert isinstance(gen, ast.GeneratorExp)
    assert tuple(g.target.id for g in gen.generators) == ROWS
    assert tuple(g.iter.id for g in gen.generators) == NAMES
    assert all(not g.ifs and not g.is_async for g in gen.generators)
    nodes, depth, terms = shape(gen.elt)
    assert nodes <= 64 and depth <= 16 and terms <= 12


def check_data(data, n):
    assert type(data) is dict and tuple(data) == NAMES
    assert all(type(name) is str for name in data)
    assert len(data["reels"]) == n
    for table in data.values():
        assert type(table) is tuple and 1 <= len(table) <= n
        if n >= 16:
            assert len(table) >= 2
        sample = table if n < 8192 else (table[0], table[len(table) // 2], table[-1])
        for row in sample:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and 0 <= v <= 1000000 for v in row)


def cut_by_piece(data):
    total = 0
    tables = (data[name] for name in NAMES)
    for stock, straight, extra, ends in product(*tables):
        runs, sections, span, stub = straight
        drops, height, bends, arc = extra
        lead, tail, loops, slack = ends
        pieces = [span] * sections + [stub] + [height] * drops + [arc] * bends
        pieces.extend([lead, tail] + [slack] * loops)
        remaining = stock[0] - sum(stock[1:])
        for _ in range(runs):
            remaining -= sum(pieces)
        total += remaining
    return total


def main():
    check_source()
    for seed in (-91, 0, 1, 2, 119, 4507, 77777, 2**66):
        for n in (1, 2, 5, 8, 9, 16):
            data = generate(seed, n)
            check_data(data, n)
            assert data == generate(seed, n)
            result = direct(data)
            assert type(result) is int and result == cut_by_piece(data)

    # Two 6000 mm runs plus 500 mm of discarded stock.
    for delta in (-1, 0, 1):
        data = {
            "reels": ((12500 + delta, 100, 200, 200),),
            "trays": ((2, 2, 2000, 500),),
            "detours": ((1, 400, 1, 300),),
            "finishes": ((200, 300, 1, 300),),
        }
        assert direct(data) == cut_by_piece(data) == delta
    check_data(generate(926, 8192), 8192)


if __name__ == "__main__":
    main()
