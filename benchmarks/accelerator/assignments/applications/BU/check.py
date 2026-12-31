"""Check the literal body, printed page positions and long-run growth."""

import ast
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import workload


def check_source():
    tree = ast.parse(Path(workload.__file__).read_text(encoding="ascii"))
    direct, = (f for f in tree.body if isinstance(f, ast.FunctionDef) and f.name == "direct")
    unpack, loop, result = direct.body[-3:]
    assert isinstance(loop, ast.For)
    assert ast.dump(loop.iter) == ast.dump(ast.parse("range(ticks)").body[0].value)
    assert tuple(x.id for x in unpack.targets[0].elts) == workload.NAMES
    assert tuple(x.id for x in result.value.elts) == workload.NAMES
    body = ast.Module(body=loop.body, type_ignores=[])
    assert ast.dump(body) == ast.dump(ast.parse(workload.SOURCE))
    assert workload.SOURCE.isascii() and len(workload.SOURCE) <= 1024
    assert len(workload.SOURCE.splitlines()) == 3


def outer_sheet(section, sheets):
    """Lay out the first and last two pages of a zero-based section."""
    sheet = section * sheets + 1
    first = (sheet - 1) * 4 + 1
    pages = range(first, first + sheets * 4)
    return sheet, sheets, pages[-1], pages[0], pages[1], pages[-2]


def compose(left, right):
    columns = tuple(zip(*right))
    return tuple(tuple(sum(a * b for a, b in zip(row, col)) for col in columns)
                 for row in left)


def long_transform(ticks):
    # Represent one literal step in homogeneous coordinates, then square.
    d = len(workload.NAMES)
    zero = workload.direct((0,) * d, 1)
    columns = []
    for i in range(d):
        unit = tuple(int(i == j) for j in range(d))
        values = workload.direct(unit, 1)
        columns.append(tuple(v - z for v, z in zip(values, zero)) + (0,))
    columns.append(zero + (1,))
    power = tuple(zip(*columns))
    axes = range(d + 1)
    result = tuple(tuple(int(i == j) for j in axes) for i in axes)
    while ticks:
        assert max(abs(v).bit_length() for row in power for v in row) <= 52
        if ticks & 1:
            result = compose(power, result)
            assert max(abs(v).bit_length() for row in result for v in row) <= 52
        ticks >>= 1
        if ticks:
            power = compose(power, power)
    return result


def check():
    check_source()
    assert workload.direct((1, 4, 16, 1, 2, 15), 1) == (5, 4, 32, 17, 18, 31)
    horizon = 10**15
    transform = long_transform(horizon)
    trials = 0
    for seed in range(-16, 48):
        initial = workload.generate(seed)
        assert initial == workload.generate(seed)
        assert type(initial) is tuple and len(initial) == len(workload.NAMES)
        assert all(type(x) is int and abs(x) <= 10**6 for x in initial)
        sheet, sheets = initial[:2]
        section, offset = divmod(sheet - 1, sheets)
        assert section >= 0 and offset == 0 and 1 <= sheets <= 8
        for ticks in (0, 1, 2, 7, 19, 63):
            result = workload.direct(initial, ticks)
            assert type(result) is tuple and all(type(x) is int for x in result)
            assert result == outer_sheet(section + ticks, sheets)
            trials += 1
        vector = tuple((value,) for value in initial + (1,))
        outcome = tuple(row[0] for row in compose(transform, vector))
        assert outcome == outer_sheet(section + horizon, sheets) + (1,)
    print(trials, "small forecasts, literal body and 64 long forecasts verified")


if __name__ == "__main__":
    check()
