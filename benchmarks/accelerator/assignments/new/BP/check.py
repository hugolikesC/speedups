"""Compare the literal loop with independent totals by origination month."""

import ast
import builtins
import keyword
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import NAMES, SOURCE, direct, generate


def check_body():
    assert type(NAMES) is tuple and 3 <= len(NAMES) <= 8
    assert len(set(NAMES)) == len(NAMES)
    for name in NAMES:
        assert re.fullmatch("[A-Za-z][A-Za-z0-9_]*", name)
        assert not keyword.iskeyword(name) and not keyword.issoftkeyword(name)
        assert not hasattr(builtins, name)
    assert len(SOURCE) <= 1024 and re.fullmatch(r"[A-Za-z0-9_ (),+*=\n-]+", SOURCE)
    assert all(line and not line.startswith(" ") for line in SOURCE.split("\n"))
    template = ast.parse(SOURCE)
    assert 1 <= len(template.body) <= 12 and len(list(ast.walk(template))) <= 200

    module = ast.parse((HERE / "workload.py").read_text(encoding="ascii"))
    function, = [node for node in module.body
                 if isinstance(node, ast.FunctionDef) and node.name == "direct"]
    unpack, loop, result = function.body
    assert isinstance(unpack, ast.Assign) and unpack.value.id == "state"
    assert tuple(field.id for field in unpack.targets[0].elts) == NAMES
    assert isinstance(loop, ast.For) and not loop.orelse
    assert ast.dump(loop.iter) == ast.dump(ast.parse("range(ticks)").body[0].value)
    literal = ast.Module(body=loop.body, type_ignores=[])
    assert ast.dump(template) == ast.dump(literal)
    assert isinstance(result, ast.Return)
    assert tuple(field.id for field in result.value.elts) == NAMES


def by_origination(state, months):
    """Use age at closing, principal conservation and exposure by instalment."""
    if months == 0:
        return state
    old = state[:3]
    first, growth, opening, paid, fees = state[3:]

    def series(count):
        # Sum of the instalment sizes of the first count new groups.
        return count * first + growth * count * (count - 1) // 2

    active = tuple(
        old[j] if j < 3 else first + (j - 3) * growth
        for j in (months, months + 1, months + 2)
    )
    old_debt = sum(i * amount for i, amount in enumerate(old, 1))
    closing = sum(i * amount for i, amount in enumerate(active, 1))
    paid += old_debt + 3 * series(months) - closing

    # The supplied opening balance sets the first fee, including on basis
    # vectors where that field can disagree with the original groups.
    fees += opening - old_debt
    for left, amount in enumerate(old, 1):
        elapsed = min(months, left)
        fees += amount * elapsed * (2 * left + 1 - elapsed) // 2
    # Each new group incurs fees on three, two, then one remaining parts.
    for age in (1, 2, 3):
        fees += (4 - age) * series(max(0, months - age))
    return active + (first + growth * months, growth, closing, paid, fees)


def check_state(state):
    assert type(state) is tuple and len(state) == len(NAMES)
    assert all(type(x) is int and abs(x) <= 1_000_000 for x in state)
    for months in (0, 1, 2, 3, 4, 5, 6, 8, 12, 19, 31, 64):
        expected = by_origination(state, months)
        actual = direct(state, months)
        assert type(actual) is tuple and all(type(x) is int for x in actual)
        assert actual == expected, (state, months, expected, actual)
    # Only the closed form is used at the largest horizon.
    assert all(abs(x).bit_length() < 128 for x in by_origination(state, 10**15))


def main():
    check_body()
    opening = (40, 50, 60, 70, 3, 320, 0, 0)
    assert direct(opening, 2) == (60, 70, 73, 76, 3, 419, 330, 700)
    for seed in range(20):
        state = generate(seed)
        assert state == generate(seed)
        assert state[5] == state[0] + 2 * state[1] + 3 * state[2]
        assert state[6:] == (0, 0)
        check_state(state)
    check_state((40, 50, 60, 70, 0, 320, 150, 400))
    check_state((0,) * len(NAMES))
    for col in range(len(NAMES)):
        check_state(tuple(int(i == col) for i in range(len(NAMES))))
    print("Source and loop match. Passed 360 small comparisons and a hand calculation.")


if __name__ == "__main__":
    main()
