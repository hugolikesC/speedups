"""Check the fixed source structurally and compare the literal loop to week totals."""

import ast
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import NAMES, SOURCE, direct, generate


def check_source():
    program = ast.parse((HERE / "workload.py").read_text(encoding="ascii"))
    function, = (node for node in program.body
                 if isinstance(node, ast.FunctionDef) and node.name == "direct")
    unpack, loop, result = function.body
    assert isinstance(unpack, ast.Assign) and isinstance(result, ast.Return)
    assert isinstance(loop, ast.For) and not loop.orelse
    assert ast.dump(loop.iter) == ast.dump(ast.parse("range(ticks)").body[0].value)
    assert tuple(name.id for name in unpack.targets[0].elts) == NAMES
    assert tuple(name.id for name in result.value.elts) == NAMES
    assert SOURCE.isascii() and len(SOURCE) <= 1024
    assert 1 <= len(SOURCE.split("\n")) <= 12
    body = ast.Module(body=loop.body, type_ignores=[])
    assert ast.dump(body) == ast.dump(ast.parse(SOURCE))


def forecast(state, ticks):
    days = state[:7]
    weeks, remainder = divmod(ticks, 7)
    due = days[remainder:] + days[:remainder]
    total = state[7] + weeks * sum(days) + sum(days[:remainder])
    return due + (total,)


def main():
    check_source()
    examples = []
    for seed in range(24):
        state = generate(seed)
        assert state == generate(seed)
        assert type(state) is tuple and len(state) == len(NAMES) == 8
        assert all(type(x) is int and 0 <= x <= 1_000_000 for x in state)
        assert all(x <= 18 for x in state[:7]) and 4 <= sum(state[:7]) <= 54
        assert state[7] <= 53 * sum(state[:7])
        examples.append(state)

    # A single booking at each offset isolates every transition and total.
    examples.extend(tuple(int(i == j) for i in range(8)) for j in range(8))
    examples.extend([(0,) * 8, (3, 0, 2, 7, 1, 0, 5, 120)])
    checks = 0
    for state in examples:
        for ticks in (*range(16), 27, 28, 29, 65):
            actual = direct(state, ticks)
            assert type(actual) is tuple and all(type(x) is int for x in actual)
            assert actual == forecast(state, ticks), (state, ticks, actual)
            checks += 1
    assert checks >= 160
    print("Verified the loop body and", checks, "calendar calculations.")


if __name__ == "__main__":
    main()
