"""Check every batch length and targeted rotation and trim boundaries."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fast import solve


def _same(got, want):
    assert type(got) is type(want), (got, want)
    if type(want) is tuple:
        assert len(got) == len(want)
        for a, b in zip(got, want):
            _same(a, b)
    else:
        assert got == want, (got, want)


def _check(app, jobs):
    expected = tuple(app.direct(*job) for job in jobs)
    _same(solve(jobs), expected)


def _turn(a, c, dx, dy):
    return ((a, -c, 0, 0, dx), (c, a, 0, 0, dy),
            (a, -c, 1, 0, dx), (c, a, 0, 1, dy))


def _walk(size, start, width, length):
    waste = tuple(start + width - i if start <= i < start + width else 0
                  for i in range(size))
    nxt = tuple((i + w + length) % size for i, w in enumerate(waste))
    queries = tuple((p, n) for p in (0, start, size - 1) for n in (0, 1, 2, 37, 200))
    return "walk", "", (nxt, waste, queries)


def main(path):
    spec = spec_from_file_location("textile", path)
    app = module_from_spec(spec)
    spec.loader.exec_module(app)
    for seed in (0, 1, 2027):
        jobs = app.generate(seed, 128)
        expected = tuple(app.direct(*job) for job in jobs)
        for count in range(1, 129):
            _same(solve(jobs[:count]), expected[:count])
    for count in range(1, 129, 7):
        _check(app, app.generate(37 * count, count))

    for a, c in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        turn = _turn(a, c, 3, -3)
        for schedule in ((turn,), (_turn(1, 0, -2, 1), turn, _turn(1, 0, 3, 2))):
            _check(app, tuple(("step", "", ((-7, 7, 0, 0), schedule, t))
                              for t in (*range(14), 117, 118, 119, 120)))
    _check(app, (_walk(8, 0, 2, 64), _walk(12, 6, 1, 66),
                 _walk(40, 27, 13, 81), _walk(37, 35, 2, 73)))
    panels = ((85, 60, 1, 100), (85, 60, 1, 100), (160, 240, 4, 500))
    bolts = ((85, 0, 2, 50), (159, 9, 13, 280), (160, 9, 13, 280))
    _check(app, tuple(("sum", app.SAMPLES, {"designs": panels[:i], "stock": bolts[:j]})
                      for i in (1, 2, 3) for j in (1, 2, 3)))
    _check(app, tuple(("ranges", app.SWATCHES, {"n": n, "margin": 4, "pitch": 40, "height": 12})
                      for n in range(19)))
    print("OK")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Supply the path to workload.py")
    main(sys.argv[1])
