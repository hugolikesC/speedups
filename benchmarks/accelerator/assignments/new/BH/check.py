"""Check the literal body and independently count service days by cohort."""

import ast
import builtins
import keyword
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from workload import NAMES, SOURCE, direct, generate


def check_body():
    assert type(NAMES) is tuple and len(NAMES) == len(set(NAMES)) == 8
    for name in NAMES:
        assert name.isascii() and name.isidentifier() and name[0].isalpha()
        assert not keyword.iskeyword(name) and not keyword.issoftkeyword(name)
        assert not hasattr(builtins, name)
    assert SOURCE.isascii() and len(SOURCE) <= 1024
    assert 1 <= len(SOURCE.split("\n")) <= 12
    assert all(s and s == s.strip() for s in SOURCE.split("\n"))
    tree = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    function, = (f for f in tree.body if isinstance(f, ast.FunctionDef) and f.name == "direct")
    unpack, loop, output = function.body
    assert tuple(x.id for x in unpack.targets[0].elts) == NAMES
    assert tuple(x.id for x in output.value.elts) == NAMES
    assert isinstance(loop, ast.For) and not loop.orelse
    assert ast.dump(loop.iter) == ast.dump(ast.parse("range(ticks)").body[0].value)
    body = ast.Module(body=loop.body, type_ignores=[])
    assert ast.dump(body) == ast.dump(ast.parse(SOURCE))


def by_cohort(state, ticks):
    # Crossing the end of a cohort's cycle consumes one service day.
    final = [0] * 7
    billed = state[-1]
    for offset, period in ((0, 3), (3, 4)):
        for phase in range(period):
            count = state[offset + phase]
            services, destination = divmod(phase + ticks, period)
            final[offset + destination] += count
            billed += count * (ticks - services)
    return (*final, billed)


def check_trials():
    # Starting both machines on their first rental day bills 2, 2, 1, 1.
    pair = (1, 0, 0, 1, 0, 0, 0, 35)
    assert direct(pair, 4) == (0, 1, 0, 1, 0, 0, 0, 41)
    for seed in range(-101, 102):
        state = generate(seed)
        assert state == generate(seed)
        assert type(state) is tuple and len(state) == len(NAMES)
        assert all(type(x) is int and 0 <= x <= 1000000 for x in state)
        assert sum(state[:-1]) == 72 and state[-1] == 0
        short = sum(state[:3])
        long = sum(state[3:7])
        assert 18 <= short <= 48
        assert direct(state, 12) == (*state[:7], 8 * short + 9 * long)
        for ticks in (0, 1, 2, 3, 4, 7, 11, 12, 13, 29):
            result = direct(state, ticks)
            assert type(result) is tuple and all(type(x) is int for x in result)
            assert result == by_cohort(state, ticks), (seed, ticks)
            assert sum(result[:3]) == short and sum(result[3:7]) == long


def check_bounds():
    for ticks in (0, 1, 2, 11, 12, 10**15 - 1, 10**15):
        assert by_cohort((0,) * 8, ticks) == (0,) * 8
        for i in range(8):
            unit = tuple(int(i == j) for j in range(8))
            column = by_cohort(unit, ticks)
            assert all(0 <= x <= max(1, ticks) for x in column)
            assert max(column).bit_length() <= 50
        state = generate(105)
        full, rest = divmod(ticks, 12)
        bonus = full * (8 * sum(state[:3]) + 9 * sum(state[3:7]))
        residual = direct(state, rest)
        expected = (*residual[:7], residual[7] + bonus)
        assert expected == by_cohort(state, ticks)
        assert expected[-1] <= 72 * ticks < 2**56


if __name__ == "__main__":
    check_body()
    check_trials()
    check_bounds()
