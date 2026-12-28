"""Compare exact mask bytes and final carries. Pass trial.py as argument one."""

from importlib.util import module_from_spec, spec_from_file_location
import sys

import workloads


def reference(payload):
    """Count whole quotas earned since the most recent disabled step."""
    _, q, jobs = payload
    answers = []
    for initial, pages in jobs:
        total = initial
        earned = 0
        mask = bytearray()
        for amount in b"".join(pages):
            if amount == 0:
                total = earned = 0
            total += amount
            count = total // q
            mask.append(255 * (count - earned))
            earned = count
        answers.append((total % q, bytes(mask)))
    return tuple(answers)


def validate(payload):
    assert type(payload) is tuple and len(payload) == 3
    kind, q, jobs = payload
    assert type(kind) is str and kind == "dither"
    assert type(q) is int and 1 <= q <= 255
    assert type(jobs) is tuple and len(repr(payload)) < 2**20
    for job in jobs:
        assert type(job) is tuple and len(job) == 2
        carry, pages = job
        assert type(carry) is int and 0 <= carry < q
        assert type(pages) is tuple
        assert all(type(p) is bytes and max(p, default=0) <= q for p in pages)


def check(trial, payload):
    validate(payload)
    expected = reference(payload)
    assert len(repr(expected)) < 2**20
    saved = []
    for solve in (trial.direct, trial.strong, trial.optimized, workloads.special):
        actual = solve(payload)
        assert type(actual) is tuple and len(actual) == len(expected)
        for i, pair in enumerate(actual):
            assert type(pair) is tuple and len(pair) == 2
            assert type(pair[0]) is int and type(pair[1]) is bytes
            assert pair == expected[i], (solve.__name__, i, payload[2][i])
        saved.append(actual)
    return expected, saved


def edges():
    yield "dither", 1, ()
    yield "dither", 10, ((3, ()), (7, (b"", b"")), (3, (bytes((4, 4, 4, 0, 6, 4)),)))
    for q in range(1, 10):
        jobs = []
        for rate in range(q + 1):
            flat = bytes((rate,)) * (2 * q + 9)
            mixed = bytes((rate, q, 0, 1, q, 0, 1, rate))
            for carry in range(q):
                jobs.append((carry, (flat, b"", mixed, flat)))
        yield "dither", q, tuple(jobs)
    for q, rate in ((100, 40), (255, 51), (255, 254)):
        data = bytes((rate,)) * 259
        pieces = data[:1], data[1:8], data[8:16], data[16:]
        jobs = []
        for carry in (0, 1, q // 2, q - 1):
            jobs.extend(((carry, (data,)), (carry, pieces),
                         (carry, (bytes((q,)) * 32, bytes(32), data))))
        yield "dither", q, tuple(jobs)


def main(path):
    spec = spec_from_file_location("assigned_trial", path)
    trial = module_from_spec(spec)
    spec.loader.exec_module(trial)
    labels = workloads.label()
    assert type(labels) is tuple and len(labels) == 2
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in labels)
    first = workloads.cases(1)
    saved = []
    for seed in (1, 2):
        cases = workloads.cases(seed)
        assert type(cases) is dict and tuple(cases) == ("ordinary", "adverse")
        assert cases == workloads.cases(seed)
        for kind, payload in cases.items():
            assert seed == 1 or first[kind] != payload
            expected, results = check(trial, payload)
            saved.append((expected, results))
            pages = [page for _, blocks in payload[2] for page in blocks]
            print(seed, kind, len(pages), "blocks", sum(map(len, pages)), "steps",
                  sum(mask.count(255) for _, mask in expected), "retained")
    count = 0
    for payload in edges():
        check(trial, payload)
        count += 1
    assert all(all(a == e for a in group) for e, group in saved)
    print("passed four jobs and", count, "edge payloads")


if __name__ == "__main__":
    main(sys.argv[1])
