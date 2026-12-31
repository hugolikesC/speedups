"""Check the step syntax and reconstruct the tap from the write position."""

import ast
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import NAMES, SOURCE, direct, generate


def check_syntax():
    assert NAMES == ("delay", "read_head", "block", "change", "following")
    assert SOURCE.isascii() and len(SOURCE) <= 1024
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    function, = (n for n in module.body if isinstance(n, ast.FunctionDef) and n.name == "direct")
    unpack, loop, result = function.body
    assert isinstance(loop, ast.For) and not loop.orelse
    assert tuple(n.id for n in unpack.targets[0].elts) == NAMES
    assert tuple(n.id for n in result.value.elts) == NAMES
    assert ast.dump(loop.iter) == ast.dump(ast.parse("range(ticks)").body[0].value)
    assert ast.dump(ast.Module(body=loop.body, type_ignores=[])) == ast.dump(ast.parse(SOURCE))


def from_writer(state, ticks):
    delay, reader, block, a, b = state
    writer = reader + delay + ticks * block
    phase = ticks % 4
    lag = delay + (0, a, a + b, b)[phase]
    changes = (a, b, -a, -b, a)
    return lag, writer - lag, block, changes[phase], changes[phase+1]


def check():
    check_syntax()
    assert direct((480, 9120, 128, 2, -3), 2) == (479, 9377, 128, -2, 3)
    signs = set()
    for seed in range(-48, 48):
        state = generate(seed)
        assert type(state) is tuple and len(state) == len(NAMES)
        assert state == generate(seed)
        assert all(type(v) is int and abs(v) <= 10**6 for v in state)
        signs.add((state[3] > 0, state[4] > 0))
        for ticks in (0, 1, 2, 3, 4, 5, 18, 31, 32, 63, 90, 129):
            result = direct(state, ticks)
            assert type(result) is tuple and all(type(v) is int for v in result)
            assert result == from_writer(state, ticks), (seed, ticks)
            assert result[0] > 0 and result[1] >= state[1]
        final = from_writer(state, 10**15)
        assert max(map(abs, final)) < 2**59
        assert from_writer(from_writer(state, 10**15 - 7), 7) == final
    assert len(signs) == 4
    print("Passed syntax, hand example, 1152 short runs and long projection identities")


if __name__ == "__main__":
    check()
