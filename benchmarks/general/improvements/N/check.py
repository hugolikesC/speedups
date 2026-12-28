"""Compare full replies of both original controls, both rivals and the fold."""

import importlib.util
import sys

from improved import improved


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def exact(got, expected, location):
    if type(got) is not type(expected):
        raise AssertionError((location, type(got), type(expected)))
    if type(expected) is tuple:
        if len(got) != len(expected):
            raise AssertionError((location, len(got), len(expected)))
        for i, (a, b) in enumerate(zip(got, expected)):
            exact(a, b, f"{location}[{i}]")
    elif got != expected:
        raise AssertionError((location, got, expected))


def folds():
    # Consecutive terms of the recurrence u' = 2u + previous.
    m, d = 13860, 5741
    n = 6100
    margin = (m - n) // 2
    yield "raster", (margin, m - margin), ((0, m, 0, 20000, d, 20000 - d),)
    size = ((1 - (n + 1) * d) // 2) % m
    yield "storage", (m, size), ((n, d),)
    phase = ((-1 - (n - 1) * d) // 2) % m
    yield "shutter", (m, phase), ((n, d, 0, m // 2),)
    yield "dimmer", 2000, ((2378, 1015, 985),)


def edges():
    for kind, settings in (("storage", (1, 0)), ("raster", (0, 0)),
                           ("shutter", (1, 0)), ("dimmer", 0)):
        yield kind, settings, ()

    # Both orientations of an asymmetric crop, odd heights and half-pixel ties.
    for h in range(1, 14):
        faces = tuple((0, h, -7, 40, a - 7, 40 + b)
                      for a in range(-h - 2, h + 3) for b in (-a, a // 2 + 1))
        for window in ((-1, h + 1), (h, h + 2), (0, h // 2), (h // 3, h),
                       (h // 4, h - h // 4), (1, max(1, h - 2))):
            yield "raster", window, faces
    yield "raster", (-4, 6), ((-4, 6, 0, 0, 7, 7), (-8, 12, -2, -2, -5, 6),
                              (-2, 3, -12, -1, -2, -2), (-7, 15, 1, 7, 2, 3))

    for m in range(1, 18):
        batches = [(0, -89), (4, 0), (1, 0)]
        for change in range(1, 2 * m + 1):
            n = (change * 5 + 1) % (2 * m + 1)
            batches.extend(((n, change), (n, -change)))
        yield "storage", (m, 0), tuple(batches)

    for period in range(1, 11):
        rows = []
        phase = 0
        for step in range(period + 1):
            for b in range(period):
                for width in range(period + 1):
                    for n in (period // 2, period + 1, 3 * period - 2):
                        rows.append((n, step, (phase - b) % period, width))
                        phase = (phase + n * step) % period
        yield "shutter", (period, 0), tuple(rows)
    yield "shutter", (20, 10), ((0, 4, 0, 20), (0, 6, 14, 11), (31, 63, 18, 9))

    for duration in range(1, 26):
        cues = []
        for delta in (-2 * duration - 1, -13, -6, -1, 0, 1, 6, 13, 2 * duration + 1):
            for n in range(duration + 1):
                cues.extend(((1, 99, 1), (duration, 99 + delta, n)))
        yield "dimmer", 99, tuple(cues)

    big = 10 ** 54 + 157
    yield "raster", (0, 23), ((-big, 2 * big, -big, 2 * big, big, 3 * big),)
    yield "storage", (big, 100 * big), ((27, 2 - big), (14, big + 1))
    yield "shutter", (big, big - 1), ((24, 3 * big // 7, big - 8, 19), (1, 1, 1, 1))
    yield "dimmer", 70, ((big, 43, 25), (2 * big, 121, 33))


def adverse():
    # Small continued fraction quotients, broken symmetry and short cues.
    yield "raster", (1227, 7100), ((0, 13860, 0, 20000, 5741, 14259),
                                   (-219, 13641, -1, 20450, 5740, 14711))
    yield "storage", (13860, 0), ((6100, 5741), (6100, -5741))
    yield "shutter", (13860, 13), ((6100, 5741, 5, 6981), (5143, 5741, 9, 4331))
    yield "dimmer", 2000, ((2378, 1015, 984), (21, 102, 7), (14, 104, 12),
                           (7, 500, 6), (15, 500, 0))


def geometry(job):
    """Count represented row terms, before period or Euclidean reduction."""
    _, (lo, hi), faces = job
    raw = residual = 0
    for top, bottom, left, right, end_left, end_right in faces:
        start, stop = max(top, lo), min(bottom, hi)
        if stop > start:
            n = stop - start
            raw += 2 * n
            dl, dr = end_left - left, end_right - right
            if dl != dr:
                unmatched = min(n, abs((start - top) - (bottom - stop)))
                residual += unmatched * (1 if dl == -dr else 2)
    print("  raster edge terms before period reduction", raw, "to", residual)


def main():
    if len(sys.argv) != 3:
        raise SystemExit("usage  check.py trial.py competitor.py")
    trial = load("original", sys.argv[1])
    challenge = load("challenger", sys.argv[2])
    others = (trial.strong, trial.optimized, challenge.competitor, improved)

    def compare(label, jobs):
        count = records = 0
        for payload in jobs:
            expected = trial.direct(payload)
            for fn in others:
                reply = fn(payload)
                exact(reply, expected, f"{label} {count} {payload[0]} {fn.__name__}")
            count += 1
            records += len(payload[2])
            if label == "folds":
                print(" ", payload[0], expected)
        print(label, count, "jobs,", records, "records")

    for seed in (1, 2):
        jobs = trial.cases(seed)
        compare(f"seed {seed}", jobs.values())
        for job in jobs.values():
            if job[0] == "raster":
                geometry(job)
    compare("folds", folds())
    compare("edges", edges())
    compare("adverse", adverse())
    print("All five implementations agree in type, value and order.")


if __name__ == "__main__":
    main()
