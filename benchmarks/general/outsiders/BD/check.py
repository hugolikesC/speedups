"""Run with python3 -B check.py /path/to/trial.py after reviewing that file."""

import importlib.util
import sys
from itertools import product

from workloads import cases, label, special


def check_job(target, job):
    assert type(job) is tuple and len(job) == 3 and len(repr(job)) < 2**20
    kind, initial, edits = job
    assert type(kind) is str and kind in ("meter", "config", "kits")
    assert type(initial) is bytes and type(edits) is tuple
    n = len(initial)
    for edit in edits:
        assert type(edit) is tuple and len(edit) == 3
        p, d, added = edit
        assert type(p) is type(d) is int and type(added) is bytes
        assert 0 <= p <= p + d <= n
        n += len(added) - d

    results = [method(job) for method in
               (target.direct, target.strong, target.optimized, special)]
    for answer in results:
        assert type(answer) is tuple and len(answer) == len(edits) + 1
        for pair in answer:
            assert type(pair) is tuple and len(pair) == 2
            assert type(pair[0]) is int and type(pair[1]) is int
        assert answer == results[0], (job, results)
    return results


def edge_jobs():
    yield "meter", b"", ()
    yield "meter", b"", ((0, 0, b"H..HHH"), (6, 0, b"M"), (0, 7, b""))
    yield "meter", b"H" + b"." * 96, (
        (0, 1, b"L"), (0, 1, b"H"), (16, 64, b"HM"), (35, 0, b"L"),
        (0, 36, b""), (0, 0, b"HHHLH"))
    yield "meter", bytes(range(256)), (
        (15, 97, b"H"), (16, 0, b"H" * 30), (0, 190, b"M"), (0, 1, b""))
    yield "meter", b"H" * 96, (
        (16, 32, b""), (16, 32, b""), (16, 0, b"MM"), (34, 0, b"H"),
        (1, 33, b"."), (0, 0, b""), (1, 1, b"H"))
    yield "config", b'a,"x,y",z\n', ((2, 1, b""), (4, 0, b"\\"), (0, 0, b'"'))
    yield "kits", b"S.P.CFBXC", ((7, 1, b""), (0, 5, b"F..B"), (4, 0, b"C"))


def main(path):
    spec = importlib.util.spec_from_file_location("reviewed_trial", path)
    target = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(target)
    names = label()
    assert type(names) is tuple and len(names) == 2
    assert all(type(t) is str and t.isascii() and 0 < len(t) <= 80 for t in names)
    retained = []
    previous = {}
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert cases(seed) == jobs
        for name, payload in jobs.items():
            assert payload != previous.get(name)
            results = check_job(target, payload)
            retained.append((payload, results))
            print(seed, name, len(payload[1]), len(payload[2]), len(results[0]))
        previous = jobs

    for job in edge_jobs():
        check_job(target, job)
    # Include all 4-symbol traces of lengths 0..4 in one online edit script.
    edits = []
    n = 0
    for width in range(5):
        for symbols in product(b"LMH.", repeat=width):
            edits.append((0, n, bytes(symbols)))
            n = width
    check_job(target, ("meter", b"", tuple(edits)))
    assert special(("meter", b"H..HHH", ((2, 0, b"M"),))) == ((22, 3), (18, 3))
    for payload, prior in reversed(retained):
        assert all(answer == target.direct(payload) for answer in prior)
    print("OK")


if __name__ == "__main__":
    main(sys.argv[1])
