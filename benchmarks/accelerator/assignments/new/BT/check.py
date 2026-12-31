"""Check the fixed body and the report using separate shift totals."""

import ast
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import NAMES, SOURCE, direct, generate


def structure():
    assert SOURCE.isascii() and len(SOURCE) <= 1024
    assert len(SOURCE.splitlines()) == 5
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    fn, = (node for node in module.body if isinstance(node, ast.FunctionDef)
           and node.name == "direct")
    initial, loop, final = fn.body
    assert tuple(node.id for node in initial.targets[0].elts) == NAMES
    assert tuple(node.id for node in final.value.elts) == NAMES
    assert isinstance(loop, ast.For)
    assert loop.iter.func.id == "range" and loop.iter.args[0].id == "ticks"
    body = ast.Module(body=loop.body, type_ignores=[])
    assert ast.dump(body) == ast.dump(ast.parse(SOURCE))


def by_shift(state, t):
    if not t:
        return state
    a, b, c, d, rows, amount, fees, _ = state
    morning, evening = (t + 1) // 2, t // 2
    sold = morning * a + evening * c
    sold += 3 * (morning * (morning - 1) + evening * (evening - 1)) // 2
    returned = morning * b + evening * d
    first = (a + 3 * morning, b)
    second = (c + 3 * evening, d)
    pending = second + first if t % 2 else first + second
    # A sale credits 1741 cents after its fee. A refund debits 1759.
    payout = amount - fees + 1741 * sold - 1759 * returned - 40 * t
    return pending + (rows + sold + returned, amount + 1750 * (sold - returned),
                      fees + 9 * sold + 9 * returned + 40 * t, payout)


def matrix(t):
    d = len(NAMES)
    offsets = by_shift((0,) * d, t)
    images = [by_shift(tuple(int(j == i) for j in range(d)), t) for i in range(d)]
    return tuple(tuple(image[k] - offsets[k] for image in images) + (offsets[k],)
                 for k in range(d))


def check():
    structure()
    assert len(NAMES) == len(set(NAMES)) == 8
    initial = (2, 1, 5, 2, 0, 0, 0, 0)
    assert direct(initial, 1) == (5, 2, 5, 1, 3, 1750, 67, 1683)
    assert direct(initial, 2) == (5, 1, 8, 2, 10, 7000, 170, 6830)
    for seed in range(-8, 24):
        state = generate(seed)
        assert state == generate(seed)
        assert type(state) is tuple and len(state) == len(NAMES)
        assert all(type(x) is int and abs(x) <= 1000000 for x in state)
        for t in (0, 1, 2, 3, 4, 9, 16, 31):
            result = direct(state, t)
            assert type(result) is tuple and all(type(x) is int for x in result)
            assert result == by_shift(state, t)

    assert all(abs(x) <= 1000000 for row in matrix(1) for x in row)
    # Posting a file replaces the payout even if its input is stale.
    probe = (13, 17, 24, 1, 93, -1750, 145, 999)
    for t in (0, 1, 2, 7):
        assert direct(probe, t) == by_shift(probe, t)
    for t in (10**15 - 1, 10**15):
        rows = matrix(t)
        assert all(abs(x) < 2**113 for row in rows for x in row)
        state = (52, 16, 100, 12, 0, 0, 0, 0)
        result = by_shift(state, t)
        assert all(abs(x) < 2**113 for x in result)
        assert result == tuple(sum(a*b for a, b in zip(row, state + (1,))) for row in rows)
        split = t // 3
        assert result == by_shift(by_shift(state, split), t - split)


if __name__ == "__main__":
    check()
