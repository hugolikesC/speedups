"""Run as python3 -B -bb check.py path/to/trial.py, with a trusted target."""

import importlib.util
import sys

from competitor import _arc, _floors, _pulse, competitor


def equal(got, expected, where):
    if type(got) is not type(expected):
        raise AssertionError((where, type(got), type(expected)))
    if type(expected) is tuple:
        if len(got) != len(expected):
            raise AssertionError((where, len(got), len(expected)))
        for i, (item, want) in enumerate(zip(got, expected)):
            equal(item, want, (where, i))
    elif got != expected:
        raise AssertionError((where, got, expected))


def literal(job):
    kind, state, stream = job
    out = []
    if kind == "raster":
        low, high = state
        for top, bottom, left, right, l2, r2 in stream:
            h, area = bottom - top, 0
            for row in range(max(low, top), min(high, bottom)):
                y = 2 * (row - top) + 1
                # Interpolate both edges in units of 1/(2*h) of a pixel.
                a = (2 * h - y) * left + y * l2
                b = (2 * h - y) * right + y * r2
                area += (h - a) // (2 * h) - (h - b) // (2 * h)
            out.append(area)
    elif kind == "storage":
        unit, size = state
        for n, delta in stream:
            blocks = slack = 0
            for _ in range(n):
                size += delta
                q, r = divmod(size, unit)
                blocks += q + (r != 0)
                slack += (-size) % unit
            out.append((size, blocks, slack))
    elif kind == "shutter":
        period, phase = state
        for n, step, opening, width in stream:
            on = 0
            for _ in range(n):
                on += (phase - opening) % period < width
                phase = (phase + step) % period
            out.append((on, phase % period))
    elif kind == "dimmer":
        for duration, goal, shown in stream:
            duty = sum(((duration - i) * state + i * goal) // duration
                       for i in range(shown))
            state = ((duration - shown) * state + shown * goal) // duration
            out.append((state, duty))
    else:
        raise ValueError(kind)
    return tuple(out)


def verify(module, job):
    want = literal(job)
    saved = competitor(job)
    for f in (module.direct, module.strong, module.optimized):
        equal(f(job), want, (job[0], f.__name__))
    equal(saved, want, job[0])
    return saved


def exhaustive():
    lines = pulses = 0
    for m in range(1, 14):
        for a in range(-15, 16):
            for b in (-m - 1, -1, 0, 1, m + 2):
                total = 0
                for n in range(15):
                    equal(_floors(n, m, a, b), total, (n, m, a, b))
                    total += (a * n + b) // m
                    lines += 1
    for m in range(1, 10):
        for a in range(m):
            for b in range(-m, 0):
                for w in range(m + 1):
                    count = 0
                    for n in range(13):
                        equal(_pulse(n, m, a, b, w), count, (n, m, a, b, w))
                        if w < m:
                            equal(_arc(n, m, a, b, w), count, ("arc", n, m, a, b, w))
                        count += (a * n + b) % m < w
                        pulses += 1
    print(lines, "signed floor checks and", pulses, "pulse checks")


def main(path):
    spec = importlib.util.spec_from_file_location("schedule_target", path)
    target = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(target)

    for seed in (1, 2):
        jobs = target.cases(seed)
        saved = {name: verify(target, job) for name, job in jobs.items()}
        for name in reversed(jobs):
            equal(competitor(jobs[name]), saved[name], (seed, name))
        print("seed", seed, "ordered replies", tuple(map(len, saved.values())))

    extra = (
        ("raster", (-2, 8), ((-4, 4, -5, 0, -1, 5), (0, 1, 0, 3, 1, 2),
                             (0, 2, 0, 1, 1, 2),
                             (2, 5, -7, -7, -9, -9), (9, 10, 0, 1, 3, 6))),
        ("storage", (9, 0), ((0, -4), (60, 1), (20, -3), (8, 0), (11, 18))),
        ("storage", (1597, 0), ((1596, 610),)),
        ("shutter", (1597, 0), ((1596, 610, 0, 799),)),
        ("shutter", (21, 19), ((3, 0, 20, 4), (0, 5, 3, 12), (19, 60, 0, 21),
                               (75, 17, 18, 6), (10, 4, 9, 0), (12, 6, 18, 13))),
        ("dimmer", 40, tuple((d, (n * 9 + d) % 57, n)
                             for d in range(1, 42) for n in range(d + 1))),
    )
    for kind, settings, records in extra:
        verify(target, (kind, settings, ()))
        verify(target, (kind, settings, records))
    for p in range(1, 11):
        closed = tuple((p, d, opening, width) for d in range(p)
                       for opening in range(p) for width in range(p + 1))
        verify(target, ("shutter", (p, p - 1), closed))
    exhaustive()

    # Large, non-enumerable schedules use the other logarithmic implementation.
    n, p = (1 << 72) + 5, (1 << 68) + 37
    large = (("raster", (-1, n), ((-7, n + 1, -31, 18, -p, p),)),
             ("storage", (p, 7), ((n, 333), (n, -333))),
             ("shutter", (p, 109), ((n, p // 3 + 23, p - 7, p // 5),)),
             ("dimmer", p, ((n, 11, n // 3), (n, 0, n - 2))))
    for job in large:
        equal(competitor(job), target.optimized(job), job[0])
    print("boundary, interrupted and large schedules passed")


if __name__ == "__main__":
    main(sys.argv[1])
