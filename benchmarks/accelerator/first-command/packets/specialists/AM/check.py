"""Compare complete ordered replies and check the underlying timetable rules."""

import importlib.util
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def same(left, right):
    if type(left) is not type(right):
        return False
    if type(right) is tuple:
        return len(left) == len(right) and all(same(a, b) for a, b in zip(left, right))
    return left == right


def affine(initial, roster, ticks):
    values = initial
    for r in range(ticks):
        old = values + (1,)
        values = tuple(sum(a*b for a, b in zip(row, old)) for row in roster[r % len(roster)])
    return values


def verify(workload, jobs):
    actual = solve(jobs)
    expected = tuple(workload.direct(*job) for job in jobs)
    assert same(actual, expected)
    for i, (kind, _, data) in enumerate(jobs):
        if kind == "step":
            assert actual[i] == affine(*data)
    return actual


def check_drafts(workload, seed, count):
    jobs = workload.generate(seed, count)
    actual = verify(workload, jobs)
    for first in range(0, count - 3, 4):
        group = {jobs[i][0]: (jobs[i][2], actual[i]) for i in range(first, first + 4)}
        (_, minutes, queries), walks = group["walk"]
        options, excursions = group["ranges"]
        (_, roster, _), _ = group["step"]
        connections, total = group["sum"]
        cycle = 2 * options["n"]
        circuit = sum(minutes[:cycle])
        assert queries[0] == (0, cycle) and walks[0] == (0, circuit)
        assert all(row[-2][-1] == circuit for row in roster)
        assert all(t[3] - t[0] == circuit for t in connections["trains"])
        assert total >= 0 and (excursions == 0) == (options["n"] == 1)


def hand(workload):
    source = {kind: text for kind, text, _ in workload.generate(7, 4)}
    trains = ((40, 2, 1, 80), (60, 3, 2, 100), (80, 1, 1, 120))
    buses = ((32, 2, 35, 1), (36, 3, 40, 2), (75, 4, 80, 3), (77, 5, 82, 4))
    route = (1, 2, 3, 0, 2, 0)
    minutes = (6, 12, 5, 17, 4, 7)
    queries = ((0, 4), (4, 0), (4, 1), (4, 6), (3, 200), (5, 2), (4, 6))
    matrix = ((1, 0, 0, 0, 15), (0, 0, 1, 0, 0),
              (1, 0, 0, 0, 40), (1, -1, 0, 1, 0))
    initial = (40, 39, 60, 0)
    jobs = (
        ("sum", source["sum"], {"buses": buses, "trains": trains}),
        ("ranges", source["ranges"], dict(n=2, ride=4, dwell=2, photo=7, extra=2)),
        ("walk", "", (route, minutes, queries)),
        ("step", "", (initial, (matrix,), 3)),
    )
    # The first two parties contribute 260 and 300 passenger-minutes.
    # The third reaches the last departure exactly and the fourth misses it.
    expected = (560, 17, ((0, 40), (4, 0), (2, 4), (3, 49), (3, 2000),
                          (1, 13), (3, 49)), (85, 95, 110, -14))
    assert same(verify(workload, jobs), expected)
    one = ("ranges", source["ranges"], dict(n=1, ride=4, dwell=2, photo=7, extra=2))
    assert verify(workload, (one,)) == (0,)


def route_boundaries(workload):
    # Verify the base and summit sidings, every possible circuit start,
    # a stop just before wrapping and two whole laps after entry.
    for legs in range(1, 19):
        cycle = 2 * legs
        route = tuple(range(1, cycle)) + (0, 0, legs)
        minutes = (6,) * (legs - 1) + (14,) + (5,) * (legs - 1) + (16, 7, 3)
        circuit = sum(minutes[:cycle])
        for start in range(len(route)):
            entry = int(start >= cycle)
            first = route[start] if entry else start
            edge = cycle - first + entry
            hops = (0, 1, edge - 1, edge, edge + 1, entry + 2 * cycle)
            queries = ((0, cycle),) + tuple((start, h) for h in hops)
            replies, = verify(workload, (("walk", "", (route, minutes, queries)),))
            assert replies[1] == (start, 0)
            assert replies[4][0] == 0
            assert replies[-1] == (first, 2 * circuit + entry * minutes[start])


def run(path):
    spec = importlib.util.spec_from_file_location("rail_workload", path)
    workload = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(workload)
    for i in range(130):
        check_drafts(workload, (1 if i % 2 else -1) * (901*i + 3), i % 13)
    for seed in (0, 18, -959, 10**25 + 101):
        check_drafts(workload, seed, 128)
    hand(workload)
    route_boundaries(workload)
    # Exercise the queue while original entries are still present, at the
    # exact turnover, and after many full rotations.
    seen = set()
    for kind, _, data in workload.generate(301, 128):
        if kind == "step":
            initial, roster, _ = data
            fleet = len(initial) - 2
            seen.add(fleet)
            for steps in (0, 1, fleet - 1, fleet, fleet + 1, 119, 120):
                verify(workload, (("step", "", (initial, roster, steps)),))
    assert seen == {1, 2, 3}
    print("130 small batches, four full batches, queue boundaries and hand cases passed")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Pass one workload.py path")
    run(sys.argv[1])
