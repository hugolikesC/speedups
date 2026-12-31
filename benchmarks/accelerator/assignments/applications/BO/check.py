"""Compare the assignment text, literal delivery loop and visit counts."""

import ast
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import workload


def check_source():
    text = workload.SOURCE
    assert type(text) is str and text.isascii() and len(text) <= 1024
    assert 1 <= len(text.split("\n")) <= 12
    assert all(line and line == line.strip() for line in text.split("\n"))
    assert all(c.isalnum() or c in "_ (),+-*=\n" for c in text)
    names = workload.NAMES
    assert type(names) is tuple and len(names) == len(set(names)) == 8
    assert all(s.isascii() and s.isidentifier() and s[0].isalpha() for s in names)

    module = ast.parse(Path(workload.__file__).read_text(encoding="utf-8"))
    fn, = (node for node in module.body
           if isinstance(node, ast.FunctionDef) and node.name == "direct")
    _, unpack, loop, result = fn.body
    assert tuple(x.id for x in unpack.targets[0].elts) == names
    assert tuple(x.id for x in result.value.elts) == names
    assert isinstance(loop, ast.For) and not loop.orelse
    assert ast.dump(loop.iter) == ast.dump(ast.parse("range(ticks)").body[0].value)
    assert [ast.dump(s) for s in loop.body] == [ast.dump(s) for s in ast.parse(text).body]


def by_visits(state, ticks):
    """Stop i is served on ticks i+1, i+4, i+7 and so on."""
    lengths, loads = state[:3], state[3:6]
    visits = tuple((ticks + 2 - i) // 3 for i in range(3))
    metres = 100 * sum(v * length for v, length in zip(visits, lengths))
    exchanges = sum(v * load for v, load in zip(visits, loads))
    seconds = metres // 5 + 45 * ticks + 15 * exchanges
    r = ticks % 3
    return (lengths[r:] + lengths[:r] + loads[r:] + loads[:r]
            + (state[6] + metres, state[7] + seconds))


def check():
    check_source()
    example = (2, 3, 5, 1, 4, 2, 0, 0)
    assert workload.direct(example, 1) == (3, 5, 2, 4, 2, 1, 200, 100)
    assert workload.direct(example, 3) == (2, 3, 5, 1, 4, 2, 1000, 440)
    checked = 0
    for seed in (*range(23), -(10**33), 2**129 + 11):
        state = workload.generate(seed)
        assert type(state) is tuple and len(state) == len(workload.NAMES)
        assert all(type(x) is int and 0 <= x <= 1000000 for x in state)
        assert all(2 <= x <= 15 for x in state[:3])
        assert all(1 <= x <= 9 for x in state[3:6])
        laps, leftover = divmod(state[6], 100 * sum(state[:3]))
        assert 0 <= laps <= 12 and not leftover
        assert by_visits(state[:6] + (0, 0), 3 * laps) == state
        for ticks in (0, 1, 2, 3, 4, 5, 11, 12, 13, 63, 64, 65):
            answer = workload.direct(state, ticks)
            assert type(answer) is tuple and all(type(x) is int for x in answer)
            assert answer == by_visits(state, ticks), (seed, ticks, answer)
            checked += 1
        # Check all three terminal phases without a long literal loop.
        for ticks in (10**15 - 2, 10**15 - 1, 10**15):
            end = by_visits(state, ticks)
            assert max(end).bit_length() <= 61
            assert workload.direct(by_visits(state, ticks - 1), 1) == end
        assert workload.generate(seed) == state
    print(checked, "small comparisons, 75 long-horizon identities and source checks passed")


if __name__ == "__main__":
    check()
