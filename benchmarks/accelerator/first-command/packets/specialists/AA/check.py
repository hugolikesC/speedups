"""Check a studio workload supplied as the sole argument."""

from copy import deepcopy
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def same(got, want):
    assert type(got) is type(want), (type(got), type(want))
    if type(want) is tuple:
        assert len(got) == len(want)
        for item, reference in zip(got, want):
            same(item, reference)
    else:
        assert type(got) is int and got == want, (got, want)


def compare(app, jobs):
    original = deepcopy(jobs)
    expected = tuple(app.direct(*job) for job in jobs)
    actual = solve(jobs)
    same(actual, expected)
    assert original == jobs
    return actual


def kiln_job(state, schedule, ticks):
    return "step", "", (state, schedule, ticks)


def check_kilns(app):
    # Distinct arrivals expose mistakes at both ends of a rotated schedule.
    fire = ((0, 0, 0, 0, 2), (1, 1, 0, 0, 0), (0, 0, 1, 0, 0), (0, 0, 0, 1, 0))
    again = ((0, 0, 0, 0, 5),) + fire[1:]
    glaze = ((1, 0, 0, 0, 3), (0, 0, 0, 0, 0), (0, 1, 1, 0, 0), (0, 0, 0, 1, 0))
    ship = ((1, 0, 0, 0, 7), (0, 1, 0, 0, 0), (0, 0, 0, 0, 0), (0, 0, 1400, 1, 0))
    state = (1, 2, 3, 0)
    double = (fire, again, glaze, ship)
    same(solve((kiln_job(state, double, 4),)), ((15, 0, 0, 11200),))
    for base in ((fire, glaze, ship), double):
        width = len(base)
        for offset in range(width):
            schedule = base[offset:] + base[:offset]
            jobs = tuple(kiln_job(state, schedule, ticks) for ticks in range(121))
            outputs = compare(app, jobs)
            same(outputs[0], state)
            pieces = sum(state[:3])
            arrivals = sum(phase[0][-1] for phase in schedule)
            for tick, (dry, bisque, ready, cents) in enumerate(outputs):
                assert cents % 1400 == 0
                assert dry + bisque + ready + cents // 1400 == pieces
                if tick >= 2 * width + 2:
                    old = outputs[tick - width]
                    assert (dry, bisque, ready) == old[:3]
                    assert cents - old[3] == arrivals * 1400
                pieces += schedule[tick % width][0][-1]


def check_edges(app):
    forms = ((100, 160, 12, 20), (101, 200, 15, 55))
    lines = ((101, 2, 1, 1), (100, 3, 0, 2), (101, 1, 0, 0))
    clay = "sum", app.CLAY, {"orders": lines, "catalogue": forms}
    nxt = (1, 2, 3, 4, 5, 0, 2, 6, 7, 8, 9, 10, 11, 12)
    costs = (10, 4, 5, 6, 7, 8) + (3,) * 8
    queries = ((13, 1), (13, 7), (13, 8), (13, 14), (13, 120), (5, 1), (0, 120))
    walk = "walk", "", (nxt, costs, queries)
    picking = ((12, 3), (6, 21), (2, 24), (2, 64), (0, 770), (0, 8), (0, 800))
    paper = "ranges", app.PAPER, {"n": 3, "copies": 2, "edge": 70}
    same(compare(app, (walk, clay, paper)), (picking, 1661, 33048))

    # Adding a stack adds just the separators required by that stack.
    for edge in (70, 170):
        jobs = tuple(("ranges", app.PAPER, {"n": n, "copies": 36, "edge": edge})
                     for n in range(1, 11))
        areas = compare(app, jobs)
        assert areas[0] == 0
        for n in range(1, 10):
            assert areas[n] - areas[n - 1] == 36 * sum((edge + 12 * g) ** 2 for g in range(n))

    # A complete circuit adds its total cost and preserves the destination.
    circuit = tuple(range(1, 30)) + (0,)
    costs = (26,) + (10,) * 29
    queries = tuple((29, t) for t in (1, 31, 61, 91, 120))
    result, = compare(app, (("walk", "", (circuit, costs, queries)),))
    same(result, ((0, 10), (0, 326), (0, 642), (0, 958), (29, 1264)))


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Supply the workload.py path as the only argument")
    path = Path(sys.argv[1]).resolve()
    assert path.name == "workload.py"
    sys.path.insert(0, str(path.parent))
    import workload as app
    assert Path(app.__file__).resolve() == path

    same(compare(app, app.generate(0, 0)), ())
    for seed in range(-80, 80):
        jobs = app.generate(seed, 1 + seed % 16)
        expected = compare(app, jobs)
        same(solve(jobs[::-1]), expected[::-1])
    for seed in (1, -319, 72, (1 << 129) + 13):
        jobs = app.generate(seed, 128)
        expected = compare(app, jobs)
        same(solve(jobs[:37]) + solve(jobs[37:]), expected)
    check_kilns(app)
    check_edges(app)


if __name__ == "__main__":
    main()
