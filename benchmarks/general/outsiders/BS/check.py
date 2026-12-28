"""Run python3 -B check.py path/to/trial.py with the inspected BS trial."""

from importlib.util import module_from_spec, spec_from_file_location
import sys

from workloads import cases, label, special


def reference(payload):
    op, rows = payload
    answers = []
    for old, new, gate, info in rows:
        out = bytearray()
        for i, (a, b, allowed) in enumerate(zip(old, new, gate)):
            if op == "proof":
                pair = bytes((a, b))
                valid = pair.isalpha() and (pair.isupper() or pair.islower())
            elif op == "scan":
                valid = (a - info[i]) ** 2 > (b - info[i]) ** 2
            else:
                stock, pack = info
                valid = b in range(0, stock[i] + 1, pack[i])
            out.append(b if allowed and valid else a)
        answers.append(bytes(out))
    return tuple(answers)


def verify_maps(jobs):
    assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
    for job in jobs.values():
        assert type(job) is tuple and job[0] == "proof" and type(job[1]) is tuple
        assert len(repr(job)) < 1 << 20
        for row in job[1]:
            assert type(row) is tuple
            a, b, g, info = row
            assert info is None and all(type(x) is bytes for x in (a, b, g))
            assert len(a) == len(b) == len(g) and set(g) <= {0, 1}
    brush, whole = (job[1] for job in jobs.values())
    assert len(brush) == len(whole)
    for i, (local, broad) in enumerate(zip(brush, whole)):
        assert local[:2] == broad[:2]
        assert all(a <= b for a, b in zip(local[2], broad[2]))
        if 0 < i < len(brush) - 1:
            assert 0 < sum(local[2]) < sum(broad[2])
    assert special(jobs["ordinary"]) != special(jobs["adverse"])


def corners():
    yield "proof", ()
    # Every pair of ASCII bytes, including punctuation next to letters.
    yield "proof", tuple((bytes([a]) * 128, bytes(range(128)), b"\x01" * 128, None)
                         for a in range(128))
    for n in (0, 1, 31, 32, 33, 63, 64, 65, 129):
        old = (b"gH-Az|\x00\xff" * 17)[:n]
        new = (b"mTQjZ.B\x00" * 17)[:n]
        gate = (b"\x01\x00\x01" * 43)[:n]
        ones = b"\x01" * n
        yield "proof", ((old, new, bytes(n), None), (old, old, ones, None),
                        (old, new, gate, None), (new, old, ones, None))
        yield "scan", ((old, new, gate, bytes([128]) * n),)
        yield "order", ((old, new, ones, (bytes([200]) * n, bytes([3]) * n)),)
    yield "scan", ((b"\x02\x02", b"\x04\x03", b"\x01\x01", b"\x03\x03"),)


def main(path):
    spec = spec_from_file_location("subject", path)
    trial = module_from_spec(spec)
    spec.loader.exec_module(trial)
    methods = (trial.direct, trial.strong, trial.optimized, special)
    saved = []

    def compare(job):
        expected = reference(job)
        for method in methods:
            value = method(job)
            assert type(value) is tuple and all(type(row) is bytes for row in value)
            assert value == expected, (method.__name__, job[0])
            saved.append((value, expected))

    names = label()
    assert type(names) is tuple and len(set(names)) == len(names) == 2
    assert all(type(x) is str and x.isascii() and 0 < len(x) <= 80 for x in names)
    previous = {}
    for seed in (1, 2):
        jobs = cases(seed)
        verify_maps(jobs)
        for name, job in jobs.items():
            assert job != previous.get(name)
            compare(job)
        assert jobs == cases(seed)
        previous = jobs
        for job in trial.cases(seed).values():
            compare(job)
    for job in corners():
        compare(job)
    assert all(reply == expected for reply, expected in saved)
    print("Paired map jobs, original jobs and boundary checks passed")


if __name__ == "__main__":
    main(sys.argv[1])
