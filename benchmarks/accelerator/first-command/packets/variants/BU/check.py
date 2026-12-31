"""Compare full ordered packets and small boundary cases with direct execution."""

from importlib.util import module_from_spec, spec_from_file_location
from math import lcm
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fast import solve


def _same(result, expected):
    assert type(result) is type(expected)
    if type(expected) is tuple:
        assert len(result) == len(expected)
        for left, right in zip(result, expected):
            _same(left, right)
    else:
        assert type(expected) is int and result == expected


def check(workload):
    def verify(jobs):
        expected = tuple(workload.direct(*job) for job in jobs)
        _same(solve(jobs), expected)

    verify(())
    rotations = {}
    approaches = {}
    for count in range(1, 129):
        jobs = workload.generate(37 * count + 19, count)
        verify(jobs)
        for kind, _, data in jobs:
            if kind == "step":
                state, schedule, _ = data
                rotations[len(state) - 1, len(schedule)] = state, schedule
            elif kind == "walk":
                nxt, cost, _ = data
                loop = nxt.index(0) + 1
                approaches[len(nxt) - loop, nxt[-1] != 0] = nxt, cost

    assert len(rotations) == 16
    for (fleet, phases), (state, schedule) in rotations.items():
        block = lcm(fleet, phases)
        ticks = (0, 1, *range(2 * block - 1, 3 * block), 119, 120)
        verify(tuple(("step", "", (state, schedule, t)) for t in ticks))

    assert len(approaches) == 13
    for nxt, cost in approaches.values():
        loop = nxt.index(0) + 1
        queries = []
        for start in (0, loop - 1, min(loop, len(nxt) - 1)):
            left = (len(nxt) if start >= loop else loop) - start
            queries.extend((start, t) for t in (0, left - 1, left, left + 1, 200))
        verify((("walk", "", (nxt, cost, tuple(queries))),))
        verify(tuple(("walk", "", (nxt, cost, (query,))) for query in queries))


if __name__ == "__main__":
    spec = spec_from_file_location("workload", sys.argv[1])
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    check(module)
