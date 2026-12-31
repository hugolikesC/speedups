"""Check the literal step and count batches independently by arrival time."""

import ast
import builtins
import keyword
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import NAMES, SOURCE, direct, generate


def check_source():
    assert type(NAMES) is tuple and len(set(NAMES)) == len(NAMES) == 8
    for name in NAMES:
        assert re.fullmatch("[A-Za-z][A-Za-z0-9_]*", name)
        assert not keyword.iskeyword(name) and not keyword.issoftkeyword(name)
        assert name not in vars(builtins)
    assert type(SOURCE) is str and len(SOURCE) <= 1024
    assert re.fullmatch(r"[a-zA-Z0-9_ (),+*=\n-]+", SOURCE)
    lines = SOURCE.split("\n")
    assert 1 <= len(lines) <= 12 and all(s and not s.startswith(" ") for s in lines)
    body = ast.parse(SOURCE)
    assert len(body.body) == len(lines)
    assert sum(1 for _ in ast.walk(body)) <= 200
    for stmt in body.body:
        assert isinstance(stmt, (ast.Assign, ast.AugAssign))
        assert sum(1 for _ in ast.walk(stmt.value)) <= 48
    for node in ast.walk(body):
        if isinstance(node, ast.Name):
            assert node.id in NAMES
        if isinstance(node, ast.Constant):
            assert type(node.value) is int and 0 <= node.value <= 1000000
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Mult):
            assert isinstance(node.left, ast.Constant) or isinstance(node.right, ast.Constant)

    module = ast.parse((HERE / "workload.py").read_text(encoding="ascii"))
    function, = (f for f in module.body if isinstance(f, ast.FunctionDef)
                 and f.name == "direct")
    unpack, loop, answer = function.body
    assert isinstance(loop, ast.For) and not loop.orelse
    assert ast.dump(loop.iter) == ast.dump(ast.parse("range(ticks)").body[0].value)
    assert ast.dump(ast.Module(body=loop.body, type_ignores=[])) == ast.dump(body)
    assert tuple(v.id for v in unpack.targets[0].elts) == NAMES
    assert tuple(v.id for v in answer.value.elts) == NAMES


def by_arrival(state, ticks):
    """Account for the time each batch spends on the line, with no tick loop."""
    old = state[:4]
    lots = state[4:6]

    def delivered(n):
        pairs, extra = divmod(max(n, 0), 2)
        return pairs * sum(lots) + extra * lots[0]

    # Trace each current location back to its initial section or delivery.
    sections = []
    for index in range(4):
        units = old[index - ticks] if ticks <= index else lots[(ticks - index - 1) % 2]
        if index >= 2 and ticks > index - 2:
            units += 2
        sections.append(units)

    # Initial stock has 4, 3, 2 or 1 intervals left. A new batch contributes
    # to each of its route intervals only if it arrived early enough.
    shipped = sum(n for i, n in enumerate(old) if ticks >= 4 - i)
    shipped += delivered(ticks - 4) + 2 * max(0, ticks - 2)
    dwell = sum(n * min(ticks, 4 - i) for i, n in enumerate(old))
    dwell += sum(delivered(ticks - age) for age in range(1, 5))
    dwell += 2 * sum(max(0, ticks - age) for age in (1, 2))

    # Total flow and changes of section index give two independent identities.
    assert sum(old) + delivered(ticks) + 2 * ticks == shipped + sum(sections)
    change = sum(i * (sections[i] - old[i]) for i in range(4))
    assert dwell == change + 4 * shipped - 4 * ticks
    order = lots[::-1] if ticks % 2 else lots
    return (*sections, *order, state[6] + shipped, state[7] + 15 * dwell)


def check_growth(probes):
    # Only closed expressions are used here. Zero and unit vectors determine
    # the offset and all columns of each affine transformation.
    for ticks in [1 << k for k in range(50)] + [10**15]:
        bias = by_arrival(probes[0], ticks)
        assert max(map(abs, bias)) <= 60 * ticks
        for initial in probes:
            result = by_arrival(initial, ticks)
            split = ticks // 2
            assert by_arrival(by_arrival(initial, split), ticks - split) == result
            assert max(abs(y - b) for y, b in zip(result, bias)) <= 60 * ticks


def check_history(start):
    # Recover a feasible steady run from the two cumulative counters.
    _, scan, seal, outfeed, _, _, shipped, seconds = start
    assert seconds % 15 == 0
    active = scan + 2 * (seal - 2) + 3 * (outfeed - 2) + 2
    served = seconds // 15 - active
    # Each side carton that left used two fewer intervals than a main carton.
    twice_side = 4 * shipped - served
    assert twice_side % 4 == 0
    cycles = twice_side // 4 + 2
    assert 4 <= cycles <= 1200
    main = shipped - twice_side // 2
    assert 0 <= main <= 10 * (cycles - 4)
    assert cycles == 4 or main % (cycles - 4) == 0


def main():
    check_source()
    probes = [(0,) * 8] + [tuple(int(i == j) for i in range(8)) for j in range(8)]
    states = probes + [(10, 10, 12, 12, 10, 10, 0, 0), (1, 0, 2, 7, 0, 10, 14, 960)]
    for seed in (*range(32), -1345, 10**18):
        start = generate(seed)
        assert type(start) is tuple and len(start) == len(NAMES)
        assert all(type(x) is int and 0 <= x <= 1000000 for x in start)
        assert start == generate(seed)
        assert all(x <= 10 for x in start[:2] + start[4:6])
        assert all(2 <= x <= 12 for x in start[2:4])
        check_history(start)
        states.append(start)
    n = 0
    for state in states:
        for ticks in (0, 1, 2, 3, 4, 5, 6, 7, 8, 13, 22, 31, 62):
            actual = direct(state, ticks)
            assert type(actual) is tuple and all(type(x) is int for x in actual)
            assert actual == by_arrival(state, ticks), (state, ticks, actual)
            n += 1
    assert n >= 160
    check_growth(probes)
    print(n, "literal comparisons passed along with source and growth checks")


if __name__ == "__main__":
    main()
