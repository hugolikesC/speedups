"""Check literal source correspondence and independent cohort accounting."""

import ast
import builtins
import keyword
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import NAMES, SOURCE, direct, generate


def check_body():
    assert type(NAMES) is tuple and len(set(NAMES)) == len(NAMES) == 8
    for name in NAMES:
        assert name.isascii() and name.isidentifier() and name[0].isalpha()
        assert name not in vars(builtins) and not keyword.iskeyword(name)
        assert not keyword.issoftkeyword(name)
    assert type(SOURCE) is str and SOURCE.isascii() and len(SOURCE) <= 1024
    lines = SOURCE.split("\n")
    assert 1 <= len(lines) <= 12 and all(line and line == line.lstrip() for line in lines)
    tree = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    function, = (node for node in tree.body
                 if isinstance(node, ast.FunctionDef) and node.name == "direct")
    assign, loop, result = function.body
    assert isinstance(assign, ast.Assign) and assign.value.id == "state"
    assert tuple(x.id for x in assign.targets[0].elts) == NAMES
    assert isinstance(loop, ast.For) and not loop.orelse
    assert ast.dump(loop.iter) == ast.dump(ast.parse("range(ticks)", mode="eval").body)
    assert ast.dump(ast.Module(body=loop.body, type_ignores=[])) == ast.dump(ast.parse(SOURCE))
    assert isinstance(result, ast.Return) and tuple(x.id for x in result.value.elts) == NAMES


def by_cohort(state, t):
    intake, growth, first, second, due, released, nights, cents = state

    def batch(day):
        if day < 0:
            return (due, second, first)[day]
        return intake + growth * day

    # The only parcels left are the last three arrival batches.
    a, b, c = batch(t - 1), batch(t - 2), batch(t - 3)
    arrivals = t * intake + growth * (t * (t - 1) // 2)
    gone = first + second + due + arrivals - (a + b + c)

    # Assign completed parcels their full lifetime totals. Adjust for
    # occupancy and charges already recorded at the opening boundary.
    days = 3 * gone + (a - first) + 2 * (b - second) + 3 * (c - due)
    fees = 100 * gone + 35 * (b - second) + 100 * (c - due)
    return batch(t), growth, a, b, c, released + gone, nights + days, cents + fees


def check():
    check_body()
    opening = (8, 2, 5, 3, 4, 20, 83, 2505)
    assert direct(opening, 1) == (10, 2, 8, 5, 3, 24, 99, 2875)
    assert direct(opening, 3) == (14, 2, 12, 10, 8, 32, 152, 4350)

    horizon = 10**15
    upper = 8540 + 180 * horizon + 3 * (horizon * (horizon - 1) // 2)
    assert (100 * upper).bit_length() <= 107
    for seed in range(-8, 32):
        state = generate(seed)
        assert type(state) is tuple and len(state) == 8
        assert all(type(x) is int and 0 <= x <= 1000000 for x in state)
        assert generate(seed) == state
        for ticks in (0, 1, 2, 3, 4, 7, 15, 32, 71):
            actual = direct(state, ticks)
            assert type(actual) is tuple and all(type(x) is int for x in actual)
            assert actual == by_cohort(state, ticks), (seed, ticks)
        final = by_cohort(state, horizon)
        assert all(0 <= x <= 100 * upper for x in final)

    # The update is linear. Unit inputs give columns of the composed map.
    assert by_cohort((0,) * 8, horizon) == (0,) * 8
    for i in range(8):
        unit = tuple(int(j == i) for j in range(8))
        for t in range(7):
            assert direct(unit, t) == by_cohort(unit, t)
        column = by_cohort(unit, horizon)
        split = horizon // 3
        assert column == by_cohort(by_cohort(unit, split), horizon - split)
        assert all(0 <= x <= 100 * upper for x in column)
    print("Passed source identity, hand examples, 360 generated trials and basis checks.")


if __name__ == "__main__":
    check()
