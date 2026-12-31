"""Compare ordered workshop answers, including types and cycle boundaries."""

import importlib.util
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fast import solve


def same(a, b):
    if type(a) is not type(b):
        return False
    if type(b) is tuple:
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    return a == b


def check(app, jobs):
    expected = tuple(app.direct(*job) for job in jobs)
    result = solve(jobs)
    assert same(result, expected)


def run(path):
    spec = importlib.util.spec_from_file_location("workshop", path)
    app = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(app)
    for count in range(129):
        check(app, app.generate((count - 57) * 107, count))

    seen = set()
    for seed in (0, 197, -5):
        for kind, source, data in app.generate(seed, 128):
            if kind == "step":
                state, cycle, _ = data
                s, p = len(state) - 1, len(cycle)
                if (s, p) in seen:
                    continue
                seen.add((s, p))
                times = (0, 1, (s - 1) * p, (s - 1) * p + 1, s * p, s * p + 1, 119, 120)
                check(app, tuple((kind, source, (state, cycle, t)) for t in times))
            elif kind == "walk":
                nxt, costs, queries = data
                length = queries[0][1]
                stops = (0, length - 1, len(nxt) - 1)
                trips = (queries[0],) + tuple(
                    (x, t) for x in stops for t in (0, 1, length - 1, length, 200)
                )
                check(app, ((kind, source, (nxt, costs, trips)),))
    assert len(seen) == 16
    print("All counts and station-period pairs checked")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Pass one workload.py path")
    run(sys.argv[1])
