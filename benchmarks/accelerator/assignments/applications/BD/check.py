"""Compare literal dock updates with arithmetic on a dispatch schedule."""

import ast
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from workload import NAMES, SOURCE, direct, generate


def check_body():
    tree = ast.parse((HERE / "workload.py").read_text(encoding="ascii"))
    function, = (f for f in tree.body if isinstance(f, ast.FunctionDef) and f.name == "direct")
    unpack, loop, result = function.body
    assert isinstance(loop, ast.For) and not loop.orelse
    assert ast.dump(loop.iter) == ast.dump(ast.parse("range(ticks)", mode="eval").body)
    assert tuple(v.id for v in unpack.targets[0].elts) == NAMES
    assert tuple(v.id for v in result.value.elts) == NAMES
    assert SOURCE.isascii() and len(SOURCE) <= 1024
    body = ast.Module(body=loop.body, type_ignores=[])
    assert ast.dump(body) == ast.dump(ast.parse(SOURCE))


def expected(state, ticks):
    first, second, a, b, shipped, minutes = state

    def prefix(n):
        # Total cartons in the first n departures, including the initial dock.
        if n < 2:
            return n * first
        pairs, extra = divmod(n - 2, 2)
        return first + second + pairs * (a + b) + extra * a

    # The dock holds the next two departures. The following two describe
    # the repeating supply in its current phase.
    totals = [prefix(ticks + i) for i in range(5)]
    batches = tuple(right - left for left, right in zip(totals, totals[1:]))
    occupied = totals[0] + totals[1] - first
    return (*batches, shipped + totals[0], minutes + 15 * occupied)


def check():
    check_body()
    assert 3 <= len(NAMES) <= 8 and len(set(NAMES)) == len(NAMES)
    states = []
    for seed in range(-16, 16):
        state = generate(seed)
        assert type(state) is tuple and len(state) == len(NAMES)
        assert all(type(v) is int and 0 <= v <= 1_000_000 for v in state)
        assert generate(seed) == state
        states.append(state)
    basis = [tuple(int(i == j) for i in range(6)) for j in range(6)]
    states.extend(basis)
    states.extend([(0,) * 6, (7, 3, 11, 0, 23, 90)])
    cases = 0
    for state in states:
        for ticks in (0, 1, 2, 3, 4, 5, 8, 15, 32, 63):
            actual = direct(state, ticks)
            assert type(actual) is tuple and all(type(v) is int for v in actual)
            assert actual == expected(state, ticks), (state, ticks, actual)
            cases += 1

    # No literal replay at the large horizon. Unit inputs expose the
    # coefficients because the update has zero constant term.
    horizon = 10**15
    for state in basis:
        column = expected(state, horizon)
        assert max(map(abs, column)) <= 30 * horizon < 2**55
        cut = horizon // 3
        assert expected(expected(state, cut), horizon - cut) == column
    print(f"Matching AST, {cases} short replays and six long-horizon coefficient checks")


if __name__ == "__main__":
    check()
