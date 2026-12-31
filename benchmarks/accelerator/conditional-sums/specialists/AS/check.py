"""Check the museum calculation by locating changes with integer bisection."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def load_application(path):
    spec = spec_from_file_location("tour_application", path)
    app = module_from_spec(spec)
    spec.loader.exec_module(app)
    return app


def roots(params, name):
    # Orient the parabola upward. Its integer vertex floor is between
    # the two integer zeros, even when the zeros coincide.
    a = params[name + "_a"]
    b = params[name + "_b"]
    c = params[name + "_c"]

    def value(x):
        return a * ((a * x + b) * x + c)

    middle = (-b) // (2 * a)
    lo, hi = 0, middle
    while lo < hi:
        x = (lo + hi) // 2
        if value(x) > 0:
            lo = x + 1
        else:
            hi = x
    first = lo
    lo, hi = middle, params["n"] - 1
    while lo < hi:
        x = (lo + hi + 1) // 2
        if value(x) > 0:
            hi = x - 1
        else:
            lo = x
    assert value(first) == value(lo) == 0
    return first, lo


def per_span(params, coverage):
    n = params["n"]
    if not n:
        return 0
    points = {0, n}
    for name in ("slot", "room", "wave"):
        for endpoint in roots(params, name):
            points.update((endpoint, endpoint + 1))
    boundaries = sorted(points)
    total = 0
    for x, end in zip(boundaries, boundaries[1:]):
        slot, room, wave = (
            params[key + "_a"] * x * x + params[key + "_b"] * x + params[key + "_c"]
            for key in ("slot", "room", "wave")
        )
        if slot == 0:
            value = params["charter"]
            coverage.add("charter")
            if room == 0:
                coverage.add("charter on gallery boundary")
            if wave == 0:
                coverage.add("charter on coach boundary")
            if room < 0:
                coverage.add("charter inside gallery")
            if room > 0 and wave > 0:
                coverage.add("charter replacing bonus")
        elif room <= 0:
            value = params["gallery"]
            coverage.add("gallery")
        elif wave > 0:
            value = params["regular"] + params["extra"]
            coverage.add("coach")
        else:
            value = params["regular"]
            coverage.add("regular")
        total += (end - x) * value
    return total


def check(app):
    coverage = set()
    trials = 0
    for seed in (-23, -1, 0, 1, 3, 5, 8, 10, 12, 13, 15, 16, 21, 34, 71, 2**80 + 11):
        for n in range(33):
            params = app.generate(seed, n)
            saved = params.copy()
            answer = solve(params)
            assert type(answer) is int and params == saved
            assert answer == app.direct(params) == per_span(params, coverage), (seed, n)
            trials += 1
        for n in (99, 100, 101, 10**9 + 19, 2**49 + 7, 10**15 - 1, 10**15):
            params = app.generate(seed, n)
            result = solve(params)
            assert type(result) is int and result == per_span(params, coverage)
        # At exact multiples of 100, all percentage endpoints scale
        # together. Each additional 100 slots adds the same capacity.
        difference = solve(app.generate(seed, 200)) - solve(app.generate(seed, 100))
        assert solve(app.generate(seed, 10**15)) - solve(app.generate(seed, 10**15 - 100)) == difference

    assert trials == 528
    assert coverage == {
        "charter", "gallery", "coach", "regular", "charter on gallery boundary",
        "charter on coach boundary", "charter inside gallery", "charter replacing bonus",
    }
    # Two charters, 22 gallery tours and 76 ordinary tours, 33 with extra places.
    assert solve(app.generate(0, 100)) == 2 * 24 + 22 * 5 + 76 * 10 + 33 * 4
    # At one departure both charter roots collapse onto the same departure.
    assert solve(app.generate(0, 1)) == 24
    # Both gallery endpoints can coincide with the coach boundaries.
    tied = app.generate(5, 5)
    assert roots(tied, "room") == roots(tied, "wave")
    assert solve(tied) == 2 * 29 + 2 * 6 + 10
    # A large late charter exactly at departure replaces an ordinary tour.
    edge = app.generate(30, 10**15)
    late = roots(edge, "slot")[1]
    assert roots(edge, "room")[1] < late == roots(edge, "wave")[1]
    assert solve(edge) == per_span(edge, coverage)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Pass the application workload.py as the sole argument")
    check(load_application(sys.argv[1]))
