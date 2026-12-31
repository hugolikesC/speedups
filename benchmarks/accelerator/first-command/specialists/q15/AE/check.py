"""Direct comparisons and independent affine checks of long previews."""

import importlib.util
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def multiply(a, b):
    columns = tuple(zip(*b))
    return tuple(tuple(sum(x * y for x, y in zip(row, col)) for col in columns)
                 for row in a)


def matrix_answer(state, schedule, ticks):
    # Homogeneous coordinates turn all timer offsets into ordinary entries.
    identity = tuple(tuple(int(i == j) for j in range(7)) for i in range(7))
    cues = tuple(cue + (identity[-1],) for cue in schedule)
    cycle = identity
    for cue in cues:
        cycle = multiply(cue, cycle)
    count, tail = divmod(ticks, len(cues))
    column = tuple((v,) for v in state + (1,))
    while count:
        if count & 1:
            column = multiply(cycle, column)
        count >>= 1
        if count:
            cycle = multiply(cycle, cycle)
    for cue in cues[:tail]:
        column = multiply(cue, column)
    return tuple(row[0] for row in column[:-1])


def check(workload):
    durations = set()
    for seed in range(220):
        ticks = seed // 20 * 4 + seed % 4
        args = workload.generate(seed, ticks)
        state, schedule, _ = args
        durations.add((schedule[0][0][2], schedule[1][0][2]))
        expected = workload.direct(*args)
        got = solve(*args)
        assert type(got) is tuple and all(type(x) is int for x in got)
        assert got == expected, (seed, ticks)
        if seed < 20:
            for t in range(9):
                assert solve(state, schedule, t) == workload.direct(state, schedule, t)
    assert len(durations) == 20

    limit = 10**15
    for seed, ticks in enumerate((limit, limit - 1, limit - 2, limit - 3,
                                  (1 << 46) + 27, 999999937)):
        args = workload.generate(seed * 341, ticks)
        got = solve(*args)
        assert got == matrix_answer(*args)
        assert type(got) is tuple and all(type(x) is int for x in got)
        state, schedule, _ = args
        assert solve(state, schedule, 0) == state
        assert solve(state, schedule, ticks - 4)[:4] == got[:4]
    print("All cue checks passed")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Pass the path to workload.py")
    spec = importlib.util.spec_from_file_location("lights_workload", sys.argv[1])
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    check(module)
