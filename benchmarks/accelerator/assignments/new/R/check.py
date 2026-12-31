"""Verify literal source correspondence and an independent daily balance."""

import ast
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import NAMES, SOURCE, direct, generate


def check_body():
    module = ast.parse((HERE / "workload.py").read_text(encoding="ascii"))
    routine, = (node for node in module.body
                if isinstance(node, ast.FunctionDef) and node.name == "direct")
    unpack, loop, result = routine.body
    assert isinstance(loop, ast.For)
    assert ast.dump(loop.iter) == ast.dump(ast.parse("range(ticks)").body[0].value)
    assert not loop.orelse and isinstance(result, ast.Return)
    assert tuple(node.id for node in unpack.targets[0].elts) == NAMES
    assert tuple(node.id for node in result.value.elts) == NAMES
    literal = ast.Module(body=loop.body, type_ignores=[])
    assert ast.dump(literal) == ast.dump(ast.parse(SOURCE))
    assert SOURCE.isascii() and len(SOURCE) <= 1024
    assert len(list(ast.walk(literal))) <= 200


def balance(state, ticks):
    """Sum whole days and the remaining shifts using the opening schedule."""
    if ticks == 0:
        return state
    _, meter, cooling, other, draw = state[:5]
    profile = state[5:]
    days, r = divmod(ticks, 3)
    volume = days * sum(profile) + sum(profile[:r])
    closing = meter + volume
    opening = closing - profile[r - 1]
    cooling_total = cooling + ticks * draw
    site_total = other + cooling + 10 * volume
    return ((opening, closing, cooling_total, site_total - cooling_total, draw)
            + profile[r:] + profile[:r])


def main():
    check_body()
    assert len(NAMES) == len(set(NAMES)) == 8
    for seed in range(-16, 16):
        state = generate(seed)
        assert state == generate(seed) and type(state) is tuple
        assert len(state) == len(NAMES)
        assert all(type(x) is int and 0 <= x <= 1_000_000 for x in state)
        assert state[1] - state[0] == state[-1]
        assert 10 * min(state[5:]) >= state[4]
        for ticks in (0, 1, 2, 3, 4, 5, 8, 12, 23, 61):
            expected = balance(state, ticks)
            actual = direct(state, ticks)
            assert type(actual) is tuple and all(type(x) is int for x in actual)
            assert actual == expected, (seed, ticks, actual, expected)

    # Use the linear formula alone for very large horizons, including each phase.
    for i in range(len(NAMES)):
        basis = tuple(int(i == j) for j in range(len(NAMES)))
        for ticks in (10**15 - 2, 10**15 - 1, 10**15):
            split = ticks // 2
            column = balance(basis, ticks)
            assert column == balance(balance(basis, split), ticks - split)
            assert max(map(abs, column)) <= 10 * ((ticks + 2) // 3)
    print("Verified literal loop, 320 small cases and 24 analytical column checks.")


if __name__ == "__main__":
    main()
