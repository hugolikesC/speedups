"""Check the written step, small motion traces and long-horizon growth."""

import ast
import builtins
import keyword
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import NAMES, SOURCE, direct, generate


def check_body():
    assert type(NAMES) is tuple and len(set(NAMES)) == len(NAMES) == 8
    for name in NAMES:
        assert name.isascii() and name.isidentifier() and name[0].isalpha()
        assert not keyword.iskeyword(name) and not keyword.issoftkeyword(name)
        assert not hasattr(builtins, name)
    assert SOURCE.isascii() and len(SOURCE) <= 1024
    assert all(c.isalnum() or c in "_ (),+-*=\n" for c in SOURCE)
    lines = SOURCE.split("\n")
    assert 1 <= len(lines) <= 12 and all(line and line == line.strip() for line in lines)
    step = ast.parse(SOURCE)
    assert all(n.id in NAMES for n in ast.walk(step) if isinstance(n, ast.Name))
    assert len(list(ast.walk(step))) <= 200

    text = (HERE / "workload.py").read_text(encoding="ascii")
    module = ast.parse(text)
    fn = next(n for n in module.body if isinstance(n, ast.FunctionDef) and n.name == "direct")
    unpack, loop, result = fn.body
    assert isinstance(unpack, ast.Assign) and unpack.value.id == "state"
    assert tuple(n.id for n in unpack.targets[0].elts) == NAMES
    assert isinstance(loop, ast.For) and not loop.orelse
    assert ast.get_source_segment(text, loop.iter) == "range(ticks)"
    assert text.splitlines()[loop.lineno:loop.end_lineno] == ["        " + line for line in lines]
    assert ast.dump(ast.Module(body=loop.body, type_ignores=[])) == ast.dump(step)
    assert isinstance(result, ast.Return) and tuple(n.id for n in result.value.elts) == NAMES


def closed_form(state, ticks):
    if ticks == 0:
        return state
    speed, ramp = state[:2]
    # Sum the arithmetic progression of speeds at the ends of ticks 1 to t.
    distance = ticks * speed + ramp * (ticks * (ticks + 1) // 2)
    last = speed + ticks * ramp
    prior = distance - last
    answer = [last, ramp]
    for x, factor in zip(state[3::2], (1, 2, 4)):
        answer.extend((x - factor * prior, x - factor * distance))
    return tuple(answer)


def check_small():
    reversal = (3, -1, 23, 20, 16, 10, 12, 0)
    assert direct(reversal, 1) == (2, -1, 20, 18, 10, 6, 0, -8)
    assert direct(reversal, 4) == (-1, -1, 17, 18, 4, 6, -12, -8)
    stale = (3, -1, -11, 20, 22, 10, -33, 0)
    assert direct(stale, 0) == stale and direct(stale, 1) == direct(reversal, 1)

    motions = set()
    count = 0
    for seed in range(-122, 123):
        state = generate(seed)
        assert type(state) is tuple and len(state) == len(NAMES)
        assert all(type(x) is int and abs(x) <= 1_000_000 for x in state)
        assert generate(seed) == state
        motions.add(state[:2])
        for old, x, factor in zip(state[2::2], state[3::2], (1, 2, 4)):
            assert old - x == factor * state[0]
        for ticks in (0, 1, 2, 7, 31, 100):
            answer = direct(state, ticks)
            assert type(answer) is tuple and all(type(x) is int for x in answer)
            assert answer == closed_form(state, ticks), (seed, ticks)
            count += 1
    assert len(motions) == 49 * 5
    return count


def apply_columns(columns, vector):
    return tuple(sum(a * b for a, b in zip(row, vector)) for row in zip(*columns))


def check_horizon():
    # The step is linear. Recover its columns from single literal ticks.
    horizon = 10**15
    indices = range(len(NAMES))
    basis = tuple(tuple(int(i == j) for i in indices) for j in indices)
    zero = (0,) * len(NAMES)
    assert direct(zero, 1) == zero
    columns = basis
    block = tuple(direct(v, 1) for v in basis)
    remaining = horizon
    while remaining:
        if remaining & 1:
            columns = tuple(apply_columns(block, v) for v in columns)
        remaining >>= 1
        if remaining:
            block = tuple(apply_columns(block, v) for v in block)
    assert columns == tuple(closed_form(v, horizon) for v in basis)
    assert max(abs(x) for col in columns for x in col) == 2 * horizon * (horizon + 1)
    assert (2 * horizon * (horizon + 1)).bit_length() == 101
    bound = 1_000_000 + 4 * (384 * horizon + horizon * (horizon + 1))
    assert bound.bit_length() == 102
    for seed in (-10**25, -1, 0, 1, 10**25):
        state = generate(seed)
        answer = apply_columns(columns, state)
        assert answer == closed_form(state, horizon)
        assert max(map(abs, answer)) <= bound


if __name__ == "__main__":
    check_body()
    cases = check_small()
    check_horizon()
    print(f"Step matched. Passed {cases} small cases and the 10**15 tick check.")
