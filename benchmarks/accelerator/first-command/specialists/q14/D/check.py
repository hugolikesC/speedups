"""Verify literal totals, the degree argument and changes at large sizes."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def load_application(filename):
    path = Path(filename)
    if path.name != "workload.py":
        raise ValueError("expected the assigned workload.py")
    spec = spec_from_file_location("catalogue", path)
    app = module_from_spec(spec)
    spec.loader.exec_module(app)
    return app


def check_differences():
    grades = []
    for grade in range(8):
        head = gain = flare = 0
        for extra in range(grade+1):
            for panel in range(grade+extra+1):
                head += 1
                gain += grade
                flare += 2*panel + 1
        grades.append((head, gain, flare))
    for expected in ((1, 0, 1), (4, 5, 12), (3, 14, 25), (0, 9, 14)):
        assert grades[0] == expected
        grades = [tuple(y-x for x, y in zip(a, b)) for a, b in zip(grades, grades[1:])]
    assert all(row == (0, 0, 0) for row in grades)


def next_grade(p):
    # For grade g, the possible heights are g+1 through 2*g+1.
    # A sail with j panels has average width base + j*flare.
    g = p["n"]
    base = p["head"] + 2*p["trim"] + g*p["gain"]

    def prefix(k):
        total = k*(k+1)//2
        squares = k*(k+1)*(2*k+1)//6
        return base*total + p["flare"]*squares

    return p["pitch"] * (prefix(2*g+1) - prefix(g))


def check(app):
    check_differences()
    for seed in range(-8, 9):
        for n in range(13):
            data = app.generate(seed, n)
            before = data.copy()
            actual = solve(data)
            assert data == before
            assert type(actual) is int and actual == app.direct(data), (seed, n)
            if n == 0:
                assert actual == 0
            elif n == 1:
                assert actual == data["pitch"]*(data["head"] + 2*data["trim"] + data["flare"])
            elif n == 2:
                width = data["head"] + 2*data["trim"]
                assert actual == data["pitch"]*(6*width + 5*data["gain"] + 14*data["flare"])

    # No large literal loops. Check absolute values using the supplied
    # independent formula and local changes using the added grade alone.
    for seed in (0, 1, 27, -101, 2**79+15):
        for n in (13, 70, 1024, 2**32, 10**15-1, 10**15):
            params = app.generate(seed, n)
            actual = solve(params)
            assert type(actual) is int and actual == app.specialist(params)
            prior = app.generate(seed, n-1)
            assert actual - solve(prior) == next_grade(prior)
    print("Checks passed")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Supply one workload.py argument")
    check(load_application(sys.argv[1]))
