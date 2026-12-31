"""Compare the literal loop with the drawing's modular dimensions."""

import ast
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import NAMES, SOURCE, direct, generate


def check_body():
    tree = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    function, = (n for n in tree.body
                 if isinstance(n, ast.FunctionDef) and n.name == "direct")
    unpack, loop, result = function.body
    assert isinstance(loop, ast.For) and not loop.orelse
    assert ast.dump(loop.iter) == ast.dump(ast.parse("range(ticks)").body[0].value)
    assert tuple(node.id for node in unpack.targets[0].elts) == NAMES
    assert tuple(node.id for node in result.value.elts) == NAMES
    body = ast.Module(body=loop.body, type_ignores=[])
    assert ast.dump(body) == ast.dump(ast.parse(SOURCE))
    assert SOURCE.isascii() and len(SOURCE) <= 1024


def by_modules(state, ticks):
    origin, first, second, mortar = state
    short, long = sorted((first, second))
    module = short + mortar
    assert long + mortar == 2 * module
    pairs, extra = divmod(ticks, 2)
    units = 3 * pairs + extra * (2 if first == long else 1)
    current, upcoming = (second, first) if extra else (first, second)
    return origin + units * module, current, upcoming, mortar


def check():
    check_body()
    assert NAMES == ("offset_mm", "face_mm", "next_face_mm", "joint_mm")
    coverage = set()
    examples = 0
    for seed in range(-100, 100):
        state = generate(seed)
        assert state == generate(seed)
        assert type(state) is tuple and len(state) == len(NAMES)
        assert all(type(x) is int and abs(x) <= 10**6 for x in state)
        origin, first, second, mortar = state
        assert 8 <= mortar <= 15 and 90 <= min(first, second) <= 140
        coverage.add((origin < 0, first < second))
        for ticks in (0, 1, 2, 3, 8, 15, 32, 97):
            actual = direct(state, ticks)
            assert type(actual) is tuple and all(type(x) is int for x in actual)
            assert actual == by_modules(state, ticks), (seed, ticks, actual)
            examples += 1
        for ticks in (10**15 - 1, 10**15):
            assert abs(by_modules(state, ticks)[0]) < 2**59
    assert len(coverage) == 4
    print("Matched the loop body and", examples, "small forecasts")


if __name__ == "__main__":
    check()
