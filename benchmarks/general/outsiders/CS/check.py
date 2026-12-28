"""Pass the target trial.py path as the first argument."""

from importlib.util import module_from_spec, spec_from_file_location
import sys

from workloads import cases, label, special


def verify(target, payload, expected=None):
    baseline = target.direct(payload)
    assert type(baseline) is tuple and len(baseline) == len(payload[2])
    assert all(type(v) is bool for v in baseline)
    if expected is not None:
        assert baseline == expected
    saved = special(payload)
    for method in (special, target.strong, target.optimized):
        value = method(payload)
        assert type(value) is tuple and all(type(v) is bool for v in value)
        assert value == baseline, (method.__name__, payload)
    assert saved == baseline
    return baseline


def check_job(target, payload):
    assert type(payload) is tuple and len(repr(payload)) < 2**20
    op, rules, rows = payload
    assert op == "point" and type(rules) is tuple and type(rows) is tuple
    assert 20 <= len(rules) <= 26 and len(rules) % 2 == 0
    limits = []
    for i in range(0, len(rules), 2):
        upper, lower = rules[i:i + 2]
        for plane in (upper, lower):
            assert type(plane) is tuple and all(type(v) is int for v in plane)
        assert upper[:2] == (i // 2, 1) and lower[:2] == (-(i // 2), -1)
        limits.append((-lower[2], upper[2]))
    expected = []
    for row in rows:
        source, point = row
        assert type(row) is tuple and type(source) is int
        assert type(point) is tuple and all(type(v) is int for v in point)
        pitch, displacement = point
        passed = True
        for low, high in limits:
            if displacement < low or displacement > high:
                passed = False
                break
            displacement += pitch
        expected.append(passed)
    actual = verify(target, payload, tuple(expected))
    print(len(rows), "passes inspected,", sum(actual), "within tolerance")


def edges(target):
    # Closed endpoints, repeated pitch with different offsets, and an
    # interior field tighter than either end of the form.
    limits = ((0, 1, 6), (0, -1, 6), (1, 1, 2), (-1, -1, 3),
              (2, 1, 6), (-2, -1, 6))
    sample = ((1, (1, 1)), (129, (1, 2)), (1, (-1, -2)), (129, (-1, -3)),
              (4, (6, -6)), (4, (6, -5)), (5, (1, 1)))
    verify(target, ("point", limits, sample),
           (True, False, True, False, True, False, True))
    for n in (0, 31, 32, 33, 65):
        rows = ((7, (0, 0)),) * n + sample * (n > 32)
        verify(target, ("point", limits, rows))
    verify(target, ("point", (), sample), (True,) * len(sample))
    verify(target, ("point", ((1, 0, 1), (-2, 5, 3), (0, 0, 1), (0, 1, 0)), sample))
    impossible = ((0, 1, 10), (0, -1, 10), (1, 1, -1), (-1, -1, -1),
                  (2, 1, 10), (-2, -1, 10))
    verify(target, ("point", impossible, sample), (False,) * len(sample))
    verify(target, ("message", ("tag", "", "note", "tag"), ((5, "ok"),) * 33))
    verify(target, ("demand", (3, 1, 2, 4),
                    ((1, (3, 1, 2, 4)), (129, (4, 1, 2, 4))) * 18))


def main(path):
    spec = spec_from_file_location("subject", path)
    target = module_from_spec(spec)
    spec.loader.exec_module(target)
    names = label()
    assert type(names) is tuple and len(names) == 2
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in names)
    edges(target)
    previous = {}
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == cases(seed)
        for name, payload in jobs.items():
            assert payload != previous.get(name)
            check_job(target, payload)
        previous = jobs
    print("All type and order checks passed.")


if __name__ == "__main__":
    main(sys.argv[1])
