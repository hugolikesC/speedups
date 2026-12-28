"""Independent interval checks and three hand-fused application controls."""
from collections import Counter
from fractions import Fraction
from math import floor, inf
from random import Random

if __package__:
    from . import experiment as e
else:
    import experiment as e


def reference(program, x):
    choices = []
    for t, left, right in program:
        below = t is not None and x < t
        choices.append(below)
        a, b, d = left if below else right
        x = floor(Fraction(a * x + b, d))
    return x, tuple(choices)


def stress(seed):
    rng = Random(seed)
    def rule():
        return rng.randrange(-4, 5), rng.randrange(-22, 23), rng.randrange(1, 8)

    rows = []
    for _ in range(65):
        program = tuple((rng.choice((None, 0, rng.randrange(-18, 19))), rule(), rule())
                        for _ in range(rng.randrange(10)))
        rows.append(program)
        for anchor in (-2**96, -13, -1, 0, 6, 2**96):
            result, (lo, hi) = e.certified(program, anchor, Counter())
            expected = reference(program, anchor)
            assert lo <= anchor <= hi and type(result) is int and result == expected[0]
            points = [anchor - 1, anchor + 1, 0, -2**110, 2**110]
            if lo != -inf:
                points.extend((lo, lo - 1))
            if hi != inf:
                points.extend((hi, hi + 1))
            for x in points:
                assert (lo <= x <= hi) == (reference(program, x) == expected)

    plans = [tuple(rows[:n]) for n in (0, 1, 7, 8, 9, 17, 65)]
    xs = [0, 0, 1, 2, -3, 2**96, -2**96, 1] + [rng.randrange(-80, 81) for _ in range(30)]
    stream = [(x, () if k % 11 == 0 else (k % 7, 6, 3, 6)) for k, x in enumerate(xs)]
    expected = tuple(tuple(tuple(reference(p, x)[0] for p in plans[i])
                           for i in ids) for x, ids in stream)
    for mode in ("direct", "cutoff", "flat", "path", "index", "auto"):
        actual, _ = e.run(plans, stream, mode)
        assert actual == expected
        assert all(type(y) is int for page in actual for row in page for y in row)


def boundaries():
    for n in (1, 7, 8, 9, 17):
        for make in (e.crossing, e.hole, e.islands, e.mixed):
            plans = tuple(make(i) for i in range(n))
            for mode in ("index", "auto"):
                report = e.Report(plans, mode)
                old = []
                for x in (-1, 2, -3, 4, -5, 6, 0, -9999, 9999, 10000, -10000):
                    wanted = tuple(reference(p, x)[0] for p in plans)
                    actual = report(x)
                    assert actual == wanted
                    old.append((actual, wanted))
                    if report.boxes is not None:
                        active = (report.root,) if report.spare is None else (report.root, report.spare)
                        assert any(lo <= x <= hi for lo, hi in active)
                        for z in (-10000, -2, -1, 0, 1, 2, 10000):
                            if any(lo <= z <= hi for lo, hi in active):
                                assert tuple(reference(p, z)[0] for p in plans) == wanted
                        for i, (lo, hi) in enumerate(report.boxes):
                            assert all(reference(plans[i], z)[0] == wanted[i]
                                       for z in (-10000, -1, 0, 1, 10000) if lo <= z <= hi)
                assert all(a == b for a, b in old)
                if make is e.crossing:
                    assert report.work["joined"] >= n
                else:
                    assert report.work["joined"] == 0


def fused(make, i):
    # Precompute constants once, exactly as with the input programs. Return
    # (value, number of nontrivial floor divisions) per row evaluation.
    if make is e.layout:
        side, gap = 1180 + 29 * i % 160, 8 + 2 * (i % 5)
        span, pane, pitch = 6 + i % 7, 560 + i % 71, 84 + 11 * i % 117 + gap
        def formula(x):
            x -= 32 if x < side else 224
            x = (x - 2 * gap) * span // 12
            x -= 20 if x < pane else 116
            return max(1, (x + gap) // pitch), 2
    elif make is e.pallets:
        needs = tuple(((2 + (i + j) % 3) * (101 + (i + j) % 5),
                       (37 * i + 13 * j) % 260) for j in range(3))
        qty = (25 + i % 30) * (35 + 7 * i % 53)
        def formula(x):
            for j, (scale, stock) in enumerate(needs, 1):
                x = (x * scale + 99) // 100 - stock
                if x <= 0:
                    return 0, j
            # Nested positive ceiling divisions fuse into one.
            return (x + qty - 1) // qty, 4
    else:
        assert make is e.media
        start, end = 100000 + 1777 * i % 22000, 12499 + 811 * i % 10000
        speed, fps = 2 + i % 4, (24, 25, 30, 50)[i % 4]
        sign, base = (-1, end) if i % 3 == 0 else (1, i % 400)
        def formula(x):
            tick = max(0, x - start) * speed // 3
            return min(end, max(0, base + sign * tick)) * fps // 1000, 2
    return formula


def compare_fused():
    for label, make, stream in e.examples():
        if make not in (e.layout, e.pallets, e.media):
            continue
        plans = [tuple(make(64 * p + i) for i in range(64)) for p in range(6)]
        formulas = [[fused(make, 64 * p + i) for i in range(64)] for p in range(6)]
        cache = {}
        calls = divisions = 0
        expected = []
        for x, ids in stream:
            page = []
            for j in ids:
                if j not in cache or cache[j][0] != x:
                    values = []
                    for fn in formulas[j]:
                        value, cost = fn(x)
                        values.append(value)
                        calls += 1
                        divisions += cost
                    cache[j] = x, tuple(values)
                page.append(cache[j][1])
            expected.append(tuple(page))
        actual, work = e.run(plans, stream, "auto")
        assert tuple(expected) == actual
        print(f"{label} | fused {calls} rows, {divisions} divisions | "
              f"auto {work['rows']} rows, {work['div'] + work['extra_div']} divisions")


def check():
    if not __debug__:
        raise RuntimeError("Run without -O")
    for seed in (1, 2):
        stress(seed)
    boundaries()
    compare_fused()


if __name__ == "__main__":
    check()
