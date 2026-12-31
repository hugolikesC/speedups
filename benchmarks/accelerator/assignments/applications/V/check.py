"""Compare literal press counters with independent edition counts."""

import ast
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from workload import NAMES, SOURCE, direct, generate


def check_body():
    assert type(NAMES) is tuple and len(set(NAMES)) == len(NAMES) == 7
    assert type(SOURCE) is str and SOURCE.isascii() and len(SOURCE) <= 1024
    assert not SOURCE.endswith("\n") and 1 <= len(SOURCE.splitlines()) <= 12
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    step = next(
        node for node in module.body
        if isinstance(node, ast.FunctionDef) and node.name == "direct"
    )
    unpack, loop, result = step.body
    assert isinstance(unpack, ast.Assign) and isinstance(result, ast.Return)
    assert tuple(x.id for x in unpack.targets[0].elts) == NAMES
    assert tuple(x.id for x in result.value.elts) == NAMES
    assert isinstance(loop, ast.For) and not loop.orelse
    assert isinstance(loop.iter, ast.Call) and loop.iter.func.id == "range"
    assert len(loop.iter.args) == 1 and loop.iter.args[0].id == "ticks"
    expected = ast.parse(SOURCE).body
    assert tuple(map(ast.dump, expected)) == tuple(map(ast.dump, loop.body))


def count_editions(state, ticks):
    a, losses_a, b, losses_b, last, printed, packed = state
    second = ticks // 2
    first = ticks - second
    dispatched = 25 * (first * a + second * b)
    spoiled = first * losses_a + second * losses_b
    if first != second:
        last = 25 * a + losses_a
        upcoming = b, losses_b, a, losses_a
    else:
        if ticks:
            last = 25 * b + losses_b
        upcoming = a, losses_a, b, losses_b
    return (*upcoming, last, printed + dispatched + spoiled, packed + dispatched)


def small():
    # Runs of 11012, 3008 and 11012 include a total of 32 rejected copies.
    sample = (440, 12, 120, 8, 0, 0, 0)
    assert direct(sample, 3) == (120, 8, 440, 12, 11012, 25032, 25000)
    for seed in range(-128, 128):
        state = generate(seed)
        assert type(state) is tuple and len(state) == len(NAMES)
        assert all(type(x) is int and 0 <= x <= 1000000 for x in state)
        assert state == generate(seed)
        # The larger city order always starts a night. Rebuild the opening
        # counters from the two orders and the number of finished runs.
        city, county = sorted((state[:2], state[2:4]), reverse=True)
        initial = (*city, *county, 0, 0, 0)
        assert direct(initial, seed % 64) == state
        assert count_editions(initial, seed % 64) == state
        for ticks in (0, 1, 2, 3, 8, 31):
            answer = direct(state, ticks)
            assert type(answer) is tuple and all(type(x) is int for x in answer)
            assert answer == count_editions(state, ticks), (seed, ticks, answer)
            _, _, other, losses, last, printed, packed = answer
            assert packed % 25 == 0 and printed >= packed
            assert last == (25 * other + losses if printed else 0)


def large():
    # Inspect the closed form, never the literal loop, at distant horizons.
    for ticks in (10**15 - 1, 10**15):
        for seed in (-77, 0, 1, 63):
            state = generate(seed)
            answer = count_editions(state, ticks)
            split = ticks // 3
            first = count_editions(state, split)
            assert answer == count_editions(first, ticks - split)
            assert max(answer).bit_length() <= 64
        # The zero input stays zero. Unit inputs give the columns of the
        # linear transformation for each requested number of press runs.
        zeros = (0,) * len(NAMES)
        assert count_editions(zeros, ticks) == zeros
        for i in range(len(NAMES)):
            unit = tuple(int(j == i) for j in range(len(NAMES)))
            column = count_editions(unit, ticks)
            assert max(column).bit_length() <= 54


if __name__ == "__main__":
    check_body()
    small()
    large()
