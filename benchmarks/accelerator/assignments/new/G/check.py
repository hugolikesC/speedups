"""Check the inert assignment text and compare placement with sheet geometry."""

import ast
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import NAMES, SOURCE, direct, generate


def check_source():
    tree = ast.parse((HERE / "workload.py").read_text(encoding="ascii"))
    (function,) = (
        node for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name == "direct"
    )
    (loop,) = (node for node in function.body if isinstance(node, ast.For))
    assert ast.dump(loop.iter) == ast.dump(ast.parse("range(ticks)").body[0].value)
    body = ast.Module(body=loop.body, type_ignores=[])
    assert ast.dump(body) == ast.dump(ast.parse(SOURCE))
    assert NAMES == ("paper_x", "trim_x", "width", "left", "right", "bleed")


def placement(state, ticks):
    """Trim guides have uniform pitch. Only odd sheets shift the paper edge."""
    if ticks == 0:
        return state
    start, _, width, left, right, bleed = state
    pitch = width - (left + right) - 2 * bleed
    distance = ticks * pitch
    guide = start + left + bleed + distance
    correction = left - right if ticks % 2 else 0
    margins = (right, left) if ticks % 2 else (left, right)
    return start + distance + correction, guide, width, *margins, bleed


def check_small(state):
    horizons = (0, 1, 2, 3, 4, 7, 12, 19, 32, 51)
    for ticks in horizons:
        actual = direct(state, ticks)
        assert type(actual) is tuple and all(type(x) is int for x in actual)
        assert actual == placement(state, ticks), (state, ticks, actual)
        x, _, width, _, right, bleed = actual
        next_x, guide, _, next_left, _, _ = direct(actual, 1)
        end = x + width - right
        beginning = next_x + next_left
        assert end - beginning == 2 * bleed
        assert 2 * guide == end + beginning
    return len(horizons)


def main():
    check_source()
    total = 0
    for seed in range(-16, 16):
        state = generate(seed)
        assert state == generate(seed)
        assert type(state) is tuple and len(state) == len(NAMES)
        assert all(type(v) is int and abs(v) <= 1_000_000 for v in state)
        x, guide, width, left, right, bleed = state
        assert guide == x + left + bleed
        assert width > left + right + 2 * bleed
        total += check_small(state)

    # Equal margins, borderless printing and a stale guide at an offset origin.
    for state in (
        (-80, 0, 2100, 50, 50, 30),
        (0, 0, 4200, 0, 0, 0),
        (-210, 47, 2970, 90, 40, 25),
    ):
        total += check_small(state)
    print(f"Matched the loop syntax and {total} small placement cases.")


if __name__ == "__main__":
    main()
