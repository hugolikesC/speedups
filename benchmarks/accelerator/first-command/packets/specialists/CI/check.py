"""Compare mixed replies with literal loops and independent museum examples."""

import importlib.util
import sys
from copy import deepcopy
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def load_workload(path):
    spec = importlib.util.spec_from_file_location("display_jobs", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def same(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for left, right in zip(actual, expected):
            same(left, right)
    else:
        assert type(actual) is int and actual == expected


def check(app, jobs):
    original = deepcopy(jobs)
    answer = solve(jobs)
    assert jobs == original
    same(answer, tuple(app.direct(*job) for job in jobs))
    return answer


def hand_cases(app):
    sources = {key: text for key, text, _ in app.generate(77, 4)}
    mounts = ((500, 2, 95, 30), (750, 3, 200, 40),
              (500, 1, 100, 35), (1000, 4, 250, 50))
    bays = ((500, 2, 800, 50), (475, 3, 760, 45), (750, 1, 1000, 60))
    program = (
        ((1, 0, 0, -1), (2, 1, 0, 3), (0, 0, 1, 4)),
        ((1, 0, 0, 0), (1, 1, 0, 1), (3, 0, 1, 7)),
        ((1, 0, 0, -1), (0, 1, 0, 0), (2, 0, 1, 0)),
    )
    tours = (
        (2, 3, 4, 1, 0),
        (25, 32, 50, 40, 65),
        ((2, 5), (4, 0), (0, 3), (3, 5), (1, 200), (2, 5), (4, 1)),
    )
    jobs = (
        ("sum", sources["sum"], {"mounts": mounts, "bays": bays}),
        ("step", "", ((130, 300, 500), program, 4)),
        ("walk", "", tours),
        ("ranges", sources["ranges"], {"n": 4, "settle": 60, "pace": 10}),
        ("sum", sources["sum"], {"mounts": mounts[::-1], "bays": bays[::-1]}),
        ("sum", sources["sum"], {"mounts": mounts[-1:], "bays": bays}),
        ("sum", sources["sum"], {"mounts": mounts, "bays": bays[:1]}),
        ("step", "", ((130, 300, 500), program, 0)),
    )
    # Two bays at 500 mm contribute 3730 mm. The 750 mm bay adds 4535 mm.
    # The four lamp readings before updates are 130, 129, 129 and 128.
    expected = (
        8265, (127, 952, 1160),
        ((0, 255), (4, 0), (0, 140), (1, 184), (1, 7200), (0, 255), (0, 65)),
        560, 8265, 0, 3730, (130, 300, 500),
    )
    same(check(app, jobs), expected)
    same(check(app, jobs[::-1]), expected[::-1])

    # Adding one case creates n comparisons with return distances 2 to 2n.
    series = tuple(("ranges", sources["ranges"], {"n": n, "settle": 360, "pace": 30})
                   for n in range(19))
    readings = check(app, series)
    assert readings[0] == readings[1] == 0
    for n in range(18):
        assert readings[n + 1] - readings[n] == n * 360 + n * (n + 1) * 30

    # Whole periods can be split at phase zero without changing the result.
    start = (240, 0, 0)
    first, full = check(app, (("step", "", (start, program, 3)),
                              ("step", "", (start, program, 120))))
    same(check(app, (("step", "", (first, program, 117)),))[0], full)
    fixed = ((240, 1), (((1, 0, 0), (0, 1, 40)),), 120)
    same(check(app, (("step", "", fixed),)), ((240, 4801),))


def main(app):
    same(check(app, app.generate(0, 0)), ())
    for seed in range(-72, 72):
        batch = app.generate(seed, 1 + (7 * seed) % 15)
        check(app, batch)
    for seed in (-11, 0, 1, 2**65 + 41):
        batch = app.generate(seed, 128)
        result = check(app, batch)
        same(solve(batch[:47]) + solve(batch[47:]), result)
    hand_cases(app)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Supply the application workload as the only argument.")
    main(load_workload(sys.argv[1]))
