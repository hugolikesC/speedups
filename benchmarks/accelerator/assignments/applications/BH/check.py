"""Check workshop snapshots, paired-row totals and large-horizon bounds."""

import ast
import builtins
import keyword
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from workload import NAMES, SOURCE, direct, generate


def check_body():
    assert type(NAMES) is tuple and 3 <= len(NAMES) == len(set(NAMES)) <= 8
    for name in NAMES:
        assert name.isascii() and name[0].isalpha() and name.isidentifier()
        assert not keyword.iskeyword(name) and not keyword.issoftkeyword(name)
        assert not hasattr(builtins, name)
    assert SOURCE.isascii() and len(SOURCE) <= 1024
    assert 1 <= len(SOURCE.split("\n")) <= 12
    source = ast.parse(SOURCE)
    program = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    routine, = (node for node in program.body
                if isinstance(node, ast.FunctionDef) and node.name == "direct")
    unpack, loop, result = routine.body
    assert tuple(node.id for node in unpack.targets[0].elts) == NAMES
    assert tuple(node.id for node in result.value.elts) == NAMES
    assert isinstance(loop, ast.For) and not loop.orelse
    assert ast.dump(loop.iter) == ast.dump(ast.parse("range(ticks)").body[0].value)
    assert ast.dump(ast.Module(body=loop.body, type_ignores=[])) == ast.dump(source)


def by_pairs(state, ticks):
    # Every complete pair adds a+b to the width. Its two rows contain
    # 2*width + 2*a + b stitches, where width is measured before the pair.
    panel, border, a, b, formed, rows = state
    pairs, odd = divmod(ticks, 2)
    width = panel + 2 * border
    first_pair = 2 * width + 2 * a + b
    final_pair = first_pair + 2 * (pairs - 1) * (a + b)
    total = formed + pairs * (first_pair + final_pair) // 2
    panel += pairs * (a + b)
    if odd:
        total += panel + a + 2 * border
        return panel + a, border, b, a, total, rows + ticks
    return panel, border, a, b, total, rows + ticks


def check_snapshot(state):
    assert type(state) is tuple and len(state) == len(NAMES)
    assert all(type(x) is int and abs(x) <= 1000000 for x in state)
    panel, border, a, b, formed, rows = state
    gain = a + b
    assert 2 <= border <= 5 and gain in (2, 4) and 0 <= rows <= 240
    assert (a, b) == ((0, gain) if rows % 2 else (gain, 0))
    # Recover the cast-on width and independently count every completed row.
    cast = panel - gain * len(range(0, rows, 2))
    assert 5 <= cast <= 25 and cast % 2 == 1
    width = cast + 2 * border
    history = []
    for row in range(rows):
        if row % 2 == 0:
            width += gain
        history.append(width)
    assert sum(history) == formed


def check_growth():
    d = len(NAMES)
    zero = (0,) * d
    for t in (0, 1, 2, 10**15 - 1, 10**15):
        offset = by_pairs(zero, t)
        assert max(map(abs, offset)) <= (t + 1)**2
        for i in range(d):
            unit = tuple(int(i == j) for j in range(d))
            result = by_pairs(unit, t)
            assert all(abs(x - y) <= (t + 1)**2 for x, y in zip(result, offset))
        for seed in (0, 17, -1):
            state = generate(seed)
            part = t // 3
            final = by_pairs(state, t)
            assert by_pairs(by_pairs(state, part), t - part) == final
            assert all(x.bit_length() < 124 for x in final)


def check():
    check_body()
    assert generate(0) == (5, 2, 2, 0, 0, 0)
    # The five successive rows contain 11, 11, 13, 13 and 15 stitches.
    assert direct(generate(0), 5) == (11, 2, 0, 2, 63, 5)
    for seed in range(-128, 129):
        state = generate(seed)
        assert state == generate(seed)
        check_snapshot(state)
        for ticks in (0, 1, 2, 3, 16, 37):
            got = direct(state, ticks)
            assert type(got) is tuple and all(type(x) is int for x in got)
            assert got == by_pairs(state, ticks), (seed, ticks)
    check_growth()


if __name__ == "__main__":
    check()
