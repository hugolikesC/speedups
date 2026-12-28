"""Pass the path to trial.py as the first argument."""

from importlib.util import module_from_spec, spec_from_file_location
from sys import argv

from workloads import cases, label, special


def reference(payload):
    tag, initial, requests = payload
    rows = list(initial)
    answers = []
    for mode, edits, lo, hi in requests:
        for start, patch in edits:
            assert 0 <= start <= len(rows) - len(patch)
            for offset, value in enumerate(patch):
                rows[start + offset] = value
        assert mode in (0, 1) and 0 <= lo <= hi <= len(rows)
        answer = bytearray()
        for i in range(lo, hi):
            row = rows[i]
            if tag == "bitmap":
                bits = bin(row)[2:] if row else ""
                answer.append(len(bits) if mode else bits.count("1"))
            elif tag == "levels":
                answer.append(sorted(row)[-1 if mode else 0])
            else:
                words = row.split()
                answer.append(sum(map(len, words)) if mode else len(words))
        answers.append(bytes(answer))
    return tuple(answers)


def edge_jobs():
    full = (1 << 255) - 1
    high = 1 << 254
    yield "bitmap", (), ()
    yield "bitmap", (), ((0, ((0, ()),), 0, 0),)
    yield "bitmap", (0, full, high, 3, 0), (
        (0, (), 1, 4),
        (1, (), 1, 4),
        (0, ((0, (15,)), (4, (full,))), 1, 4),
        (1, ((1, (0, 1)), (2, (full, high))), 1, 4),
        (0, (), 1, 4),
        (1, ((0, (high, 0, 0, 0, 0)),), 2, 2),
        (0, (), 0, 5),
        (1, ((5, ()),), 0, 5),
    )
    yield "bitmap", (0,) * 65, (
        (1, (), 0, 65),
        (0, tuple((i, (high,)) for i in range(0, 65, 2)), 0, 65),
        (1, (), 0, 65),
        (0, ((31, (full, 0, full)),), 30, 34),
    )
    yield "levels", (b"\0\xff", b"\x04"), (
        (0, (), 0, 2), (1, (), 0, 2), (0, ((1, (b"\xff",)),), 0, 2))
    yield "copy", (b"", b"   ", b"A" * 255), (
        (0, (), 0, 3), (1, ((0, (b" a b  c ",)),), 0, 3), (0, (), 0, 3))


def main(path):
    spec = spec_from_file_location("subject", path)
    trial = module_from_spec(spec)
    spec.loader.exec_module(trial)
    methods = (trial.direct, trial.strong, trial.optimized, special)
    saved = []

    def compare(payload):
        expected = reference(payload)
        for method in methods:
            result = method(payload)
            assert type(result) is tuple and all(type(x) is bytes for x in result)
            assert result == expected, (method.__name__, payload, result, expected)
            saved.append((result, expected))

    names = label()
    assert type(names) is tuple and len(names) == 2
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in names)
    for seed in (1, 2):
        jobs = cases(seed)
        assert tuple(jobs) == ("ordinary", "adverse") and jobs == cases(seed)
        for name, payload in jobs.items():
            tag, rows, requests = payload
            assert tag == "bitmap" and len(repr(payload)) < 2**20
            assert type(payload) is type(rows) is type(requests) is tuple
            assert all(type(r) is int and 0 <= r < 1 << 96 for r in rows)
            for mode, edits, lo, hi in requests:
                assert type(edits) is tuple
                assert all(type(x) is int for x in (mode, lo, hi))
                for start, patch in edits:
                    assert type(patch) is tuple and type(start) is int
                    assert all(type(r) is int and 0 <= r < 1 << 96 for r in patch)
            compare(payload)
            print(seed, name, len(rows), "rooms", len(requests), "requests")
    for job in edge_jobs():
        compare(job)
    assert all(answer == expected for answer, expected in saved)
    print("ok")


if __name__ == "__main__":
    if not __debug__ or len(argv) != 2:
        raise SystemExit("usage: python3 -B check.py path/to/trial.py")
    main(argv[1])
