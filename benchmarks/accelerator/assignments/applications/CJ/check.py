"""Validate the literal statements and compare with exact crossing counts."""

import ast
import builtins
import keyword
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import workload


def check_source():
    names = workload.NAMES
    assert type(names) is tuple and 3 <= len(names) <= 8 and len(set(names)) == len(names)
    for name in names:
        assert name.isascii() and name.isidentifier() and name[0].isalpha()
        assert not keyword.iskeyword(name) and not keyword.issoftkeyword(name)
        assert not hasattr(builtins, name)
    text = workload.SOURCE
    assert type(text) is str and text.isascii() and len(text) <= 1024
    assert all(ch.isalnum() or ch in "_ (),+-*=\n" for ch in text)
    lines = text.split("\n")
    assert 1 <= len(lines) <= 12 and all(line and line == line.strip() for line in lines)

    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    direct, = (node for node in module.body
               if isinstance(node, ast.FunctionDef) and node.name == "direct")
    unpack, loop, result = direct.body
    assert isinstance(unpack, ast.Assign) and isinstance(loop, ast.For)
    assert isinstance(result, ast.Return)
    assert tuple(x.id for x in unpack.targets[0].elts) == names
    assert tuple(x.id for x in result.value.elts) == names
    parsed = ast.parse(text)
    assert [ast.dump(line) for line in parsed.body] == [ast.dump(line) for line in loop.body]
    assert {x.id for x in ast.walk(parsed) if isinstance(x, ast.Name)} == set(names)


def by_direction(state, ticks):
    first, second, shift, balance = state
    pairs, odd = divmod(ticks, 2)
    distance = pairs * (first + second) + odd * first
    routes = (second, first) if odd else (first, second)
    return (*routes, shift + distance, balance - distance)


def check():
    check_source()
    # Starting at 400 metres, three crossings cover 400 + 475 + 400.
    assert workload.direct((400, 475, 800, 1000), 3) == (475, 400, 2075, -275)
    directions = set()
    for seed in range(-12, 20):
        state = workload.generate(seed)
        assert state == workload.generate(seed)
        assert type(state) is tuple and len(state) == len(workload.NAMES)
        assert all(type(x) is int and abs(x) <= 1000000 for x in state)
        assert 350 <= min(state[:2]) < max(state[:2]) <= 3925
        directions.add(state[0] < state[1])
        for ticks in (0, 1, 2, 3, 4, 7, 16, 29, 64, 101):
            got = workload.direct(state, ticks)
            assert type(got) is tuple and all(type(x) is int for x in got)
            assert got == by_direction(state, ticks), (seed, ticks)
            assert got[2] + got[3] == state[2] + state[3]
        for ticks in (10**15 - 1, 10**15):
            end = by_direction(state, ticks)
            assert all(abs(x).bit_length() <= 62 for x in end)
            assert by_direction(by_direction(state, 13), ticks - 13) == end
    assert directions == {True, False}


if __name__ == "__main__":
    check()
