"""Run with the path of the submitted trial.py as the only argument."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys

from competitor import competitor


def equal(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            equal(a, b)
    else:
        assert actual == expected


def stress(seed, app, n):
    draw = Random(seed).random

    def pick(bound):
        return int(draw() * bound)

    def action(i):
        if app == "price":
            return i, (-15000, -5000, 0, 2500)[i % 4], (i % 11) - 4
        if app == "paint":
            return i, i % 9 - 5
        return "desk-" + str(i)

    sizes = tuple(256 if j == 0 else 2 + j % 4 for j in range(n))

    def rule(i):
        if not n or i % 7 == 0:
            return (), action(i)
        c = i % n
        v = pick(sizes[c])
        if i % 5 == 0:
            tests = ((c, v), (c, (v + 1) % sizes[c]))
        elif i % 3 == 0:
            tests = ((c, v), (c, v))
        else:
            tests = ((c, v),)
        return tests, action(i)

    base = tuple(( ((j, sizes[j] - 1),), action(j)) for j in range(n))
    initial = base + (rule(0),) * 2 + tuple(rule(i) for i in range(1, 69))
    total = len(initial)
    patches = []
    for step in range(11):
        if step == 0:
            pos, drop, add = 0, 0, ()
        elif step == 1:
            pos, drop, add = n, 2, (((), action(99)), ((), action(100)))
        elif step == 2:
            pos, drop, add = 0, 1, (rule(77), rule(80), rule(81))
        elif step == 3:
            pos, drop, add = total, 0, (rule(88),)
        elif step == 4:
            pos, drop, add = 0, total, ()
        else:
            pos = pick(total + 1)
            drop = pick(total - pos + 1)
            add = tuple(rule(12 * step + i) for i in range(pick(10)))
        total += len(add) - drop
        fields = (bytes(n), bytes(x - 1 for x in sizes), bytes(n))
        fields += tuple(bytes(pick(x) for x in sizes) for _ in range(4))
        records = tuple((x, "default" if app == "route" else (i % 2) + 1)
                        for i, x in enumerate(fields))
        patches.append((pos, drop, add, () if step == 6 else records))
    return app, sizes, initial, tuple(patches)


def paint_counts(payload):
    _, _, initial, batches = payload
    rows = list(initial)
    seen = set()
    emitted = built = 0
    for pos, remove, insert, records in batches:
        if remove or insert:
            rows[pos:pos + remove] = insert
            seen.clear()
        for fields, width in records:
            ids = tuple(i for i, (tests, _) in enumerate(rows)
                        if all(fields[j] == v for j, v in tests))
            emitted += len(ids)
            if (ids, width) not in seen:
                built += len(ids)
                seen.add((ids, width))
    return emitted, built


def main(path):
    spec = spec_from_file_location("submitted_trial", path)
    target = module_from_spec(spec)
    spec.loader.exec_module(target)
    saved = []
    for seed in (1, 2):
        jobs = target.cases(seed)
        for label, payload in jobs.items():
            expected = target.direct(payload)
            equal(target.strong(payload), expected)
            equal(target.optimized(payload), expected)
            got = competitor(payload)
            equal(got, expected)
            saved.append((got, expected))
            extra = paint_counts(payload) if payload[0] == "paint" else ()
            print(seed, label, len(got), *extra)
        equal(tuple(jobs.items()), tuple(target.cases(seed).items()))
        for app in ("price", "paint", "route"):
            for n in (*range(10), 13):
                payload = stress(seed, app, n)
                expected = target.direct(payload)
                equal(competitor(payload), expected)
                equal(target.optimized(payload), expected)
                equal(competitor((app, (), (), ())), ())
    for actual, expected in saved:
        equal(actual, expected)
    print("Complete values, types and saved answers passed.")


if __name__ == "__main__":
    main(sys.argv[1])
