"""Check the literal loop against a count of weeks by reservation cohort."""

import ast
import builtins
import keyword
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import NAMES, SOURCE, direct, generate


def check_source():
    assert type(NAMES) is tuple and 3 <= len(NAMES) == len(set(NAMES)) <= 8
    for name in NAMES:
        assert name.isascii() and name.isidentifier() and name[0].isalpha()
        assert not keyword.iskeyword(name) and not keyword.issoftkeyword(name)
        assert name not in vars(builtins)
    assert SOURCE.isascii() and len(SOURCE) <= 1024
    assert all(c.isalnum() or c in "_ (),+-*=\n" for c in SOURCE)
    lines = SOURCE.split("\n")
    assert 1 <= len(lines) <= 12 and all(line and line[0] != " " for line in lines)
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    function, = (node for node in module.body
                 if isinstance(node, ast.FunctionDef) and node.name == "direct")
    unpack, loop, result = function.body
    assert tuple(node.id for node in unpack.targets[0].elts) == NAMES
    assert isinstance(loop, ast.For) and not loop.orelse
    assert loop.iter.func.id == "range" and len(loop.iter.args) == 1
    assert loop.iter.args[0].id == "ticks"
    assert tuple(node.id for node in result.value.elts) == NAMES
    written = ast.parse(SOURCE).body
    assert len(written) == len(lines)
    assert tuple(map(ast.dump, written)) == tuple(map(ast.dump, loop.body))


def by_cohort(state, weeks):
    """Count all first, second and third billed weeks independently."""
    held, starts, second, expires, ramp, gpu_weeks, balance = state
    permanent = held - second - expires

    def bookings(count):
        count = max(0, count)
        return starts * count + ramp * count * (count - 1) // 2

    def cohort(index):
        if index == -2:
            return expires
        if index == -1:
            return second
        return starts + index * ramp

    existing = second * min(weeks, 2) + expires * min(weeks, 1)
    new = bookings(weeks) + bookings(weeks - 1) + bookings(weeks - 2)
    usage = permanent * weeks + existing + new
    carried = permanent + cohort(weeks - 1) + cohort(weeks - 2)
    # Deposit payments less refunds equal the change in collateral held.
    net_funding = 500000 * weeks - 8400 * usage - 2500 * (carried - held)
    return (carried, cohort(weeks), cohort(weeks - 1), cohort(weeks - 2),
            ramp, gpu_weeks + usage, balance + net_funding)


def check_growth():
    size = len(NAMES)
    origin = (0,) * size
    axes = [tuple(int(i == j) for i in range(size)) for j in range(size)]
    for weeks in (1, 2, 3, 10**15):
        offset = by_cohort(origin, weeks)
        columns = [by_cohort(axis, weeks) for axis in axes]
        limit = 1_000_000 if weeks == 1 else 10**6 * (weeks + 1)**2
        for i, constant in enumerate(offset):
            assert abs(constant) <= limit
            assert all(abs(column[i] - constant) <= limit for column in columns)
        for state in [origin, *axes]:
            projected = by_cohort(state, weeks)
            if weeks <= 3:
                assert direct(state, weeks) == projected
            else:
                split = weeks // 3
                intermediate = by_cohort(state, split)
                assert by_cohort(intermediate, weeks - split) == projected
        assert (limit * (size * 1_000_000 + 1)).bit_length() < 150


def main():
    check_source()
    check_growth()
    trial = (12, 3, 2, 1, 2, 100, 50000)
    assert direct(trial, 1) == (14, 5, 3, 2, 2, 115, 419000)
    assert direct(trial, 2) == (17, 7, 5, 3, 2, 134, 751900)
    checked = 0
    for seed in range(24):
        state = generate(seed)
        assert state == generate(seed)
        assert type(state) is tuple and len(state) == len(NAMES)
        assert all(type(x) is int and abs(x) <= 1_000_000 for x in state)
        for weeks in (0, 1, 2, 3, 4, 5, 7, 8, 12, 13, 26, 52, 80):
            actual = direct(state, weeks)
            assert type(actual) is tuple and all(type(x) is int for x in actual)
            assert actual == by_cohort(state, weeks), (seed, weeks, actual)
            assert actual[0] - actual[2] - actual[3] == state[0] - state[2] - state[3]
            checked += 1
    assert checked >= 160
    print("Verified loop syntax, hand calculations, growth and", checked, "small states")


if __name__ == "__main__":
    main()
