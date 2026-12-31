"""Check the step against arrival dates and conservation of stock."""

import ast
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import NAMES, SOURCE, direct, generate


def check_body():
    tree = ast.parse((HERE / "workload.py").read_text(encoding="ascii"))
    function, = (node for node in tree.body
                 if isinstance(node, ast.FunctionDef) and node.name == "direct")
    unpack, loop, result = function.body
    assert tuple(node.id for node in unpack.targets[0].elts) == NAMES
    assert tuple(node.id for node in result.value.elts) == NAMES
    assert isinstance(loop, ast.For) and not loop.orelse
    assert ast.dump(loop.iter) == ast.dump(ast.parse("range(ticks)", mode="eval").body)
    assert ast.dump(ast.Module(body=loop.body, type_ignores=[])) == ast.dump(ast.parse(SOURCE))
    assert type(NAMES) is tuple and len(set(NAMES)) == len(NAMES) == 7
    assert type(SOURCE) is str and SOURCE.isascii() and len(SOURCE) <= 1024


def by_arrival(state, days):
    initial = state[:3]
    loads = state[3:5]
    pairs, odd = divmod(days, 2)
    intake = 12 * (pairs * sum(loads) + odd * loads[0])

    def lot(date):
        if date <= 0:
            return initial[-date]
        return 12 * loads[(date - 1) % 2]

    final = tuple(lot(days - age) for age in range(3))
    dispatched = sum(initial) + intake - sum(final)
    # Released kits account for three nights each. Correct for nights
    # already billed on opening stock and those due on closing stock.
    change = sum((i + 1) * (final[i] - initial[i]) for i in range(3))
    nights = state[6] + 3 * dispatched + change
    return final + loads[odd:] + loads[:odd] + (state[5] + dispatched, nights)


def main():
    check_body()
    d = len(NAMES)
    states = [(0,) * d]
    states.extend(tuple(int(i == j) for i in range(d)) for j in range(d))
    for seed in range(-10, 10):
        state = generate(seed)
        assert type(state) is tuple and len(state) == d and state == generate(seed)
        assert all(type(x) is int and 0 <= x <= 1_000_000 for x in state)
        states.append(state)
    for state in states:
        for days in (0, 1, 2, 3, 4, 5, 6, 7, 11, 12, 23, 40):
            got = direct(state, days)
            assert type(got) is tuple and all(type(x) is int for x in got)
            assert got == by_arrival(state, days), (state, days, got)
        # Only the closed form is used for the two large horizons.
        for days in (10**15 - 1, 10**15):
            end = by_arrival(state, days)
            assert max(x.bit_length() for x in end) <= 60
            assert end == by_arrival(by_arrival(state, 7), days - 7)
    print("Verified literal body, 336 small snapshots and closed-form growth checks")


if __name__ == "__main__":
    main()
