"""Compare the daily ledger with totals derived from each delivery's stay."""

import ast
import builtins
import keyword
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import workload


def check_source():
    names = workload.NAMES
    assert type(names) is tuple and len(set(names)) == len(names) == 8
    for name in names:
        assert re.fullmatch(r"[A-Za-z][A-Za-z_0-9]*", name)
        assert not keyword.iskeyword(name) and not keyword.issoftkeyword(name)
        assert name not in vars(builtins)
    source = workload.SOURCE
    assert type(source) is str and len(source) <= 1024
    assert re.fullmatch(r"[A-Za-z0-9_ (),+*=\n-]+", source)
    lines = source.split("\n")
    assert 1 <= len(lines) <= 12 and all(line and line == line.strip() for line in lines)
    block = ast.parse(source)
    assert len(list(ast.walk(block))) <= 200
    assert all(n.id in names for n in ast.walk(block) if isinstance(n, ast.Name))

    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    direct, = (f for f in module.body if isinstance(f, ast.FunctionDef) and f.name == "direct")
    unpack, loop, result = direct.body
    assert isinstance(unpack, ast.Assign) and unpack.value.id == "state"
    assert tuple(n.id for n in unpack.targets[0].elts) == names
    assert isinstance(loop, ast.For) and not loop.orelse
    assert ast.dump(loop.iter) == ast.dump(ast.parse("range(ticks)").body[0].value)
    assert ast.dump(ast.Module(body=loop.body, type_ignores=[])) == ast.dump(block)
    assert isinstance(result, ast.Return) and tuple(n.id for n in result.value.elts) == names


def by_delivery(state, days):
    """Charge full stays, then deduct days beyond the end of the horizon."""
    if not days:
        return state
    first, second = state[:2], state[2:4]
    held_small, held_large, oldest, initial = state[4:]
    first_count, second_count = (days + 1) // 2, days // 2
    small = first_count * first[0] + second_count * second[0]
    large = first_count * first[1] + second_count * second[1]
    last, other = (first, second) if days % 2 else (second, first)
    small_days = held_small + 2 * small - last[0]
    large_days = oldest + min(days, 2) * held_large + 3 * large - 2 * last[1]
    if days >= 2:
        large_days -= other[1]
    carry = last + (other[1] if days >= 2 else held_large,)
    manifests = second + first if days % 2 else first + second
    return manifests + carry + (initial + small_days + 2 * large_days,)


def check():
    check_source()
    basis = [tuple(int(i == j) for i in range(8)) for j in range(8)]
    states = [(0,) * 8, *basis]
    for seed in range(20):
        state = workload.generate(seed)
        assert type(state) is tuple and len(state) == 8
        assert state == workload.generate(seed)
        assert all(type(v) is int and 0 <= v <= 1_000_000 for v in state)
        # Recover the standard cartons whose two-day stay has already ended.
        past = state[7] - state[4] - 2 * state[5] - 4 * state[6]
        assert past % 2 == 0 and 4 <= past // 2 <= 28
        states.append(state)
    assert len(set(states)) == len(states)
    for state in states:
        for days in (0, 1, 2, 3, 4, 5, 8, 13, 24, 31, 46, 63):
            got = workload.direct(state, days)
            assert type(got) is tuple and all(type(v) is int for v in got)
            assert got == by_delivery(state, days), (state, days, got)

    # Check composition and coefficient bounds without a long literal run.
    horizon = 10**15
    split = horizon // 3
    columns = []
    for unit in basis:
        full = by_delivery(unit, horizon)
        assert full == by_delivery(by_delivery(unit, split), horizon - split)
        columns.append(full)
    assert all(sum(map(abs, row)) <= 8 * horizon + 1 for row in zip(*columns))


if __name__ == "__main__":
    check()
