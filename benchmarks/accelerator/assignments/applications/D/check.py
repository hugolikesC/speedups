"""Verify the static assignment block and an independent row-count model."""

import ast
import inspect
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import NAMES, SOURCE, direct, generate


def syntax():
    assert SOURCE.isascii() and len(SOURCE) <= 1024
    assert 1 <= len(SOURCE.splitlines()) <= 12
    assert type(NAMES) is tuple and len(set(NAMES)) == len(NAMES) == 8
    function = ast.parse(inspect.getsource(direct)).body[0]
    unpack, loop, result = function.body
    assert tuple(item.id for item in unpack.targets[0].elts) == NAMES
    assert tuple(item.id for item in result.value.elts) == NAMES
    assert isinstance(loop, ast.For) and not loop.orelse
    assert ast.dump(loop.iter) == ast.dump(ast.parse("range(ticks)", mode="eval").body)
    body = ast.Module(body=loop.body, type_ignores=[])
    assert ast.dump(body) == ast.dump(ast.parse(SOURCE))


def by_rows(state, ticks):
    lanes, a, b, sleeves, hem, banding, finished, idle = state
    initial = (banding, hem, sleeves)

    def row(i):
        if i < 3:
            return initial[i]
        return (a, b)[(i - 3) % 2]

    def prefix(count):
        if count <= 3:
            return sum(initial[:count])
        pairs, extra = divmod(count - 3, 2)
        return sum(initial) + pairs * (a + b) + extra * a

    # Each stage sees a different window of the same row sequence.
    used = sum(prefix(ticks + lag) - prefix(lag) for lag in range(3))
    return (lanes, row(ticks + 3), row(ticks + 4), row(ticks + 2),
            row(ticks + 1), row(ticks), finished + prefix(ticks),
            idle + 3 * lanes * ticks - used)


def long_check(state, ticks):
    # Once the initial three rows have gone, every two ticks process
    # both trays at all three stages and restore the six noncounter fields.
    pairs, extra = divmod(ticks - 3, 2)
    early = direct(state, 3 + extra)
    per_pair = state[1] + state[2]
    finished = early[6] + pairs * per_pair
    idle = early[7] + pairs * (6 * state[0] - 3 * per_pair)
    result = early[:6] + (finished, idle)
    assert result == by_rows(state, ticks)
    return result


def main():
    syntax()
    example = (4, 3, 2, 4, 1, 2, 13, 40)
    assert direct(example, 1) == (4, 2, 3, 3, 4, 1, 15, 45)
    for seed in range(-120, 120):
        state = generate(seed)
        assert state == generate(seed)
        assert type(state) is tuple and len(state) == len(NAMES)
        assert all(type(v) is int and 0 <= v <= 1_000_000 for v in state)
        assert max(state[1:6]) <= state[0]
        assert (3 * state[6] + 2 * state[5] + state[4] + state[7]) % (3 * state[0]) == 0
        for ticks in (0, 1, 2, 3, 4, 5 + seed % 43):
            actual = direct(state, ticks)
            assert type(actual) is tuple and all(type(v) is int for v in actual)
            assert actual == by_rows(state, ticks), (seed, ticks)

    for ticks in (10**15 - 1, 10**15):
        long_check(example, ticks)
        for column in range(len(NAMES)):
            unit = tuple(int(i == column) for i in range(len(NAMES)))
            assert all(abs(v) <= 3 * ticks for v in long_check(unit, ticks))
    print("Matched the loop AST, 1440 small runs and two long-horizon calculations.")


if __name__ == "__main__":
    main()
