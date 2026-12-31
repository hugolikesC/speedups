"""Verify the written loop using the start dates of the workshop cohorts."""

import ast
import inspect
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import NAMES, SOURCE, direct, generate


def check_syntax():
    assert NAMES == ("intake", "alternate", "second", "third", "enrolled", "visits", "completed")
    assert SOURCE.isascii() and len(SOURCE) <= 1024
    lines = SOURCE.split("\n")
    assert 1 <= len(lines) <= 12 and all(line and line == line.strip() for line in lines)
    function = ast.parse(inspect.getsource(direct)).body[0]
    unpack, loop, result = function.body
    assert tuple(x.id for x in unpack.targets[0].elts) == NAMES
    assert tuple(x.id for x in result.value.elts) == NAMES
    assert isinstance(loop, ast.For) and not loop.orelse
    assert ast.dump(loop.iter) == ast.dump(ast.parse("range(ticks)").body[0].value)
    assert ast.dump(ast.Module(body=loop.body, type_ignores=[])) == ast.dump(ast.parse(SOURCE))


def by_start_date(state, weeks):
    a, b, earlier, oldest, enrolled, visits, completed = state

    def cohort(index):
        if index == -2:
            return oldest
        if index == -1:
            return earlier
        return (a, b)[index % 2]

    def new_starts(length):
        pairs, extra = divmod(max(0, length), 2)
        return pairs * (a + b) + extra * a

    # Each new cohort contributes at its start, one week later and two weeks later.
    starts = new_starts(weeks)
    returns = new_starts(weeks - 1) + earlier * min(weeks, 1)
    finishes = new_starts(weeks - 2) + oldest * min(weeks, 1) + earlier * (weeks >= 2)
    return (cohort(weeks), cohort(weeks + 1), cohort(weeks - 1), cohort(weeks - 2),
            enrolled + starts, visits + starts + returns + finishes, completed + finishes)


def main():
    check_syntax()
    states = []
    for seed in range(-8, 24):
        state = generate(seed)
        assert type(state) is tuple and len(state) == len(NAMES)
        assert all(type(x) is int and 0 <= x <= 10**6 for x in state)
        assert state == generate(seed)
        states.append(state)
    basis = [tuple(int(i == j) for j in range(7)) for i in range(7)]
    tests = 0
    for state in states + basis + [(0,) * 7, (10**6,) * 7]:
        for weeks in (0, 1, 2, 3, 4, 5, 6, 9, 16, 27, 52, 103):
            actual = direct(state, weeks)
            assert type(actual) is tuple and all(type(v) is int for v in actual)
            assert actual == by_start_date(state, weeks), (state, weeks)
            if state in states:
                _, _, second, third, enrolled, visits, completed = actual
                assert enrolled == completed + second + third
                assert visits == 3 * completed + second + 2 * third
            tests += 1
        for weeks in (10**15 - 1, 10**15):
            long_run = by_start_date(state, weeks)
            assert long_run == by_start_date(by_start_date(state, weeks - 17), 17)
            assert max(map(abs, long_run)) <= (3 * weeks + 1) * 10**6
            if state in basis:
                assert max(map(abs, long_run)) <= 3 * weeks
    print(tests, "direct checks passed along with syntax and large-horizon checks")


if __name__ == "__main__":
    main()
