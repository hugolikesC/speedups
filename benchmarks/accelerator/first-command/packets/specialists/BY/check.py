"""Differential checks and independent identities for the textile jobs."""

from copy import deepcopy
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def compare(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            compare(a, b)
    else:
        assert type(actual) is int and actual == expected, (actual, expected)


def verify(app, jobs):
    original = deepcopy(jobs)
    expected = tuple(app.direct(*j) for j in jobs)
    result = solve(jobs)
    compare(result, expected)
    assert jobs == original
    return result


def totals(app):
    text = {kind: source for kind, source, _ in app.generate(1, 4)}
    panel = (110, 120, 3, 150)
    for designs in (1, 3, 4, 18):
        for stock in (1, 3, 4, 18):
            for width in (109, 110, 111):
                job = ("sum", text["sum"], {
                    "designs": (panel,) * designs,
                    "stock": ((width, 2, 5, 80),) * stock,
                })
                unit = 122 * 3 * 5 + 230 if width >= 110 else 0
                assert verify(app, (job,)) == (unit * designs * stock,)
    for pitch, height, margin in ((8, 40, 1), (40, 12, 4)):
        jobs = tuple(("ranges", text["ranges"], {
            "pitch": pitch, "height": height, "margin": margin, "n": n
        }) for n in range(19))
        areas = verify(app, jobs)
        assert areas[0] == 0
        for n in range(1, 19):
            extra = sum(height * (k * pitch + 2 * margin) for k in range(1, n + 1))
            assert areas[n] - areas[n - 1] == extra


def screen(turn, dx, dy):
    a, b = ((1, 0), (0, -1), (-1, 0), (0, 1))[turn % 4]
    return ((a, b, 0, 0, dx), (-b, a, 0, 0, dy),
            (a, b, 1, 0, dx), (-b, a, 0, 1, dy))


def registration(app):
    state = (-7, 7, 0, 0)
    slide = (screen(0, 3, -2),)
    for t in (0, 1, 2, 119, 120):
        triangular = t * (t + 1) // 2
        result, = verify(app, (("step", "", (state, slide, t)),))
        assert result == (-7 + 3*t, 7 - 2*t, -7*t + 3*triangular, 7*t - 2*triangular)
    for period in range(1, 5):
        prefix = (1, 0, 2)[:period - 1]
        for net_turn in range(4):
            turns = prefix + ((net_turn - sum(prefix)) % 4,)
            block = tuple(screen(turn, 3 - i, i - 2) for i, turn in enumerate(turns))
            ticks = tuple(range(5 * period + 1)) + (119, 120, 8 * period)
            jobs = tuple(("step", "", (state, block, t)) for t in ticks)
            results = verify(app, jobs)
            if net_turn:
                x, y, sx, sy = results[4 * period]
                assert (x, y) == state[:2]
                assert results[-1] == (x, y, 2 * sx, 2 * sy)


def cutting(app):
    for size in (8, 12, 17, 40):
        width = size // 3
        for stride in range(size):
            length = 60 + (stride - 60) % size
            for left, right in ((0, 1), (1, width + 1), (size - width, size)):
                waste = tuple(right - i if left <= i < right else 0 for i in range(size))
                nxt = tuple((i + length + w) % size for i, w in enumerate(waste))
                starts = (0, left, right - 1, right % size, size - 1)
                requests = tuple((i, t) for i in starts for t in (0, 31, 200))
                job = ("walk", "", (nxt, waste, requests))
                answers, = verify(app, (job,))
                # Cutting 31 panels, then 169 from the resulting phase,
                # must spend the same fabric as a single 200-panel run.
                more = tuple((end, 169) for end, loss in answers[1::3])
                rest, = verify(app, (("walk", "", (nxt, waste, more)),))
                for i, (end, loss) in enumerate(rest):
                    assert answers[3*i] == (starts[i], 0)
                    combined = answers[3*i + 1][1] + loss
                    assert answers[3*i + 2] == (end, combined)
                    assert end == (starts[i] + 200*length + combined) % size


def main(path):
    spec = spec_from_file_location("textile_workload", path)
    app = module_from_spec(spec)
    spec.loader.exec_module(app)
    for seed in range(-72, 72):
        verify(app, app.generate(seed, 1 + seed % 15))
    for seed in (-50, 0, 87519, 2**78 + 9):
        jobs = app.generate(seed, 128)
        result = verify(app, jobs)
        compare(solve(jobs[::-1]), result[::-1])
        compare(solve(jobs[:7]) + solve(jobs[7:]), result)
    totals(app)
    registration(app)
    cutting(app)
    print("All checks passed")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Provide one path to workload.py")
    main(sys.argv[1])
