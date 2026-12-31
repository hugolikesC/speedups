"""Test against small proofs, absolute dot positions and finite differences."""

from importlib.util import module_from_spec, spec_from_file_location
from math import comb
from os.path import abspath, dirname
import sys

sys.path.insert(0, dirname(abspath(__file__)))
from specialist import solve


def load_workload(path):
    spec = spec_from_file_location("leaflet_workload", path)
    app = module_from_spec(spec)
    spec.loader.exec_module(app)
    return app


def position_totals():
    # Pick the absolute panel for the dot first. The band must include
    # that panel and the center, so its two endpoints vary independently.
    panels = marks = 0
    yield (panels, marks)
    for center in range(1, 6):
        for dot in range(2 * center + 1):
            starts = 1 + min(center, dot)
            ends = 1 + 2 * center - max(center, dot)
            panels += dot * starts * ends
            marks += starts * ends
        yield (panels, marks)


def differences(column):
    leading = []
    while column:
        leading.append(column[0])
        column = [b - a for a, b in zip(column, column[1:])]
    return tuple(leading)


def verify(params, expected):
    original = params.copy()
    result = solve(params)
    assert params == original and type(result) is int
    assert result == expected, (params, result, expected)


def check(app):
    seen = set()
    for seed in range(247):
        params = app.generate(seed, seed % 9)
        seen.add((params["pitch"], params["inset"]))
        verify(params, app.direct(params))
    assert len(seen) == 19 * 13
    for seed in (-23, 0, 91, 10**12 + 1):
        verify(app.generate(seed, 0), 0)
        one = app.generate(seed, 1)
        verify(one, 8 * (one["pitch"] + one["inset"]))

    panels, marks = map(differences, zip(*position_totals()))
    assert panels == (0, 8, 46, 92, 78, 24)
    assert marks == (0, 8, 19, 18, 6, 0)
    for n in (5, 26, 101, 2**31 - 1, 10**12, 10**15 - 1, 10**15):
        index_sum = sum(c * comb(n, k) for k, c in enumerate(panels))
        count = sum(c * comb(n, k) for k, c in enumerate(marks))
        for seed in (0, 9, 17, 109, 2**32 + 3):
            p = app.generate(seed, n)
            pitch, inset = p["pitch"], p["inset"]
            verify(p, pitch * index_sum + inset * count)
            # Adding only the final sheet size contributes (n+1)^3 dots.
            delta = solve(p) - solve(app.generate(seed, n - 1))
            assert delta == (n + 1)**3 * (n * pitch + inset)
    print("All checks passed")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("supply the designated workload.py")
    check(load_workload(sys.argv[1]))
