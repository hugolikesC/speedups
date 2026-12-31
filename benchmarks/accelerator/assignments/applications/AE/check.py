"""Compare trolley steps with independent counts of visits to each leg."""

import ast
import builtins
import keyword
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import NAMES, SOURCE, direct, generate


def check_body():
    assert type(NAMES) is tuple and len(set(NAMES)) == len(NAMES) == 8
    for name in NAMES:
        assert name.isascii() and name[0].isalpha() and name.isidentifier()
        assert name not in vars(builtins) and not keyword.iskeyword(name)
        assert not keyword.issoftkeyword(name)
    assert SOURCE.isascii() and len(SOURCE) <= 1024
    lines = SOURCE.split("\n")
    assert 1 <= len(lines) <= 12
    assert all(line and line == line.lstrip() for line in lines)
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    function, = (node for node in module.body
                 if isinstance(node, ast.FunctionDef) and node.name == "direct")
    assign, loop, result = function.body
    assert isinstance(assign, ast.Assign) and isinstance(loop, ast.For)
    assert isinstance(result, ast.Return) and not loop.orelse
    assert tuple(x.id for x in assign.targets[0].elts) == NAMES
    assert tuple(x.id for x in result.value.elts) == NAMES
    assert ast.dump(loop.iter) == ast.dump(ast.parse("range(ticks)", mode="eval").body)
    body = ast.Module(body=loop.body, type_ignores=[])
    assert ast.dump(body) == ast.dump(ast.parse(SOURCE))


def by_leg(state, ticks):
    # Leg i occurs at step numbers i, i+3, i+6, ... starting from zero.
    visits = tuple((ticks + 2 - i) // 3 for i in range(3))
    moves = sum(times * load for times, load in zip(visits, state[:3]))
    moving = sum(times * duration for times, duration in zip(visits, state[3:6]))
    shift = ticks % 3
    schedule = tuple(state[group + (shift + i) % 3] for group in (0, 3) for i in range(3))
    return schedule + (state[6] + moves, state[7] + moving + 10 * ticks + 8 * moves)


def check():
    check_body()
    hand = (4, 7, 0, 30, 35, 44, 12, 507)
    assert direct(hand, 1) == (7, 0, 4, 35, 44, 30, 16, 579)
    assert direct(hand, 3) == hand[:6] + (23, 734)

    for seed in range(-10, 30):
        state = generate(seed)
        assert type(state) is tuple and len(state) == len(NAMES)
        assert all(type(x) is int and 0 <= x <= 1000000 for x in state)
        assert state == generate(seed)
        for ticks in (0, 1, 2, 3, 4, 5, 9, 22, 53):
            observed = direct(state, ticks)
            assert type(observed) is tuple and all(type(x) is int for x in observed)
            assert observed == by_leg(state, ticks), (state, ticks)
        # Only the closed form is used for very long itineraries.
        horizon = 10**15
        first = horizon // 2 + 1
        final = by_leg(state, horizon)
        assert final == by_leg(by_leg(state, first), horizon - first)
        assert max(final).bit_length() <= 58

    # Recover the composed coefficients from the closed form on unit inputs.
    for ticks in (10**15 - 2, 10**15 - 1, 10**15):
        offset = by_leg((0,) * 8, ticks)
        assert offset == (0,) * 7 + (10 * ticks,)
        for i in range(8):
            column = by_leg(tuple(int(j == i) for j in range(8)), ticks)
            assert all(abs(c - b).bit_length() <= 54 for c, b in zip(column, offset))
    print("Passed source identity, two hand checks, 360 small cases and growth checks.")


if __name__ == "__main__":
    check()
