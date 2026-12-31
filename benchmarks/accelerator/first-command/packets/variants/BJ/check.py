"""Check every batch length against the supplied direct routines."""

import importlib.util
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fast import solve


def same(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            same(a, b)
    else:
        assert actual == expected, (actual, expected)


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Supply the workload.py path")
    spec = importlib.util.spec_from_file_location("orchestra", sys.argv[1])
    app = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(app)
    shapes = set()
    packing = set()
    trips = set()
    for count in range(1, 129):
        jobs = app.generate(4111 * (count - 67), count)
        expected = tuple(app.direct(*job) for job in jobs)
        answers = solve(jobs)
        same(answers, expected)
        for (kind, _, data), answer in zip(jobs, answers):
            if kind == "step":
                state, schedule, ticks = data
                shapes.add((len(state), len(schedule)))
                assert sum(answer) == sum(state) and min(answer) >= 0
                if ticks == 0:
                    assert answer == state
            elif kind == "walk":
                nxt, cost, queries = data
                trips.add(len(queries) == 1)
                assert answer[0] == (0, sum(cost[:nxt.index(0) + 1]))
            elif kind == "sum":
                packing.add(len(data["lots"]) == len({row[0] for row in data["pads"]}))
    assert len(shapes) == 16 and len(packing) == len(trips) == 2
    print("Checked all 128 batch sizes and 16 transfer shapes")


if __name__ == "__main__":
    main()
