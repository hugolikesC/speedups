"""Run differential checks against a local trial module given on the command line."""

import importlib.util
import sys

from workloads import cases, label, special


def _load(path):
    spec = importlib.util.spec_from_file_location("tested_trial", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _expected(payload):
    kind, initial, steps = payload
    assert kind == "paint" and type(kind) is str
    assert type(initial) is tuple and type(steps) is tuple
    assert all(type(x) is int and 0 <= x <= 255 for x in initial)
    for op in steps:
        assert type(op) is tuple and len(op) == 5
        assert all(type(x) is int for x in op)
        lo, hi, keep, _, _ = op
        assert 0 <= lo <= hi <= len(initial) and 0 <= keep <= 256

    result = []
    for i, value in enumerate(initial):
        for lo, hi, keep, intercept, slope in steps:
            if lo <= i < hi:
                target = (intercept + slope * i) // 256
                assert 0 <= target <= 255
                # Round the signed change, with half steps toward +infinity.
                value += ((target - value) * (256 - keep) + 128) // 256
        result.append(value)
    return tuple(result)


def _edge_jobs():
    yield "paint", (), ((0, 0, 0, 0, 0),)
    yield "paint", (23,), ()
    yield "paint", (0, 1, 8, 255), (
        (0, 1, 128, 256, 0), (1, 2, 128, 0, 0),
        (1, 4, 256, 0, 0), (2, 2, 0, 0, 0), (3, 4, 255, 1, 1))
    yield "paint", (242,) * 12, (
        (3, 9, 0, -3 * 4096, 4096),
        (1, 12, 73, 11 * 3281, -3281),
        (5, 9, 0, 8 * 512, -512),
        (8, 12, 241, 14 * 256 + 239, 117))
    # Leave four or five separated runs of the first two operations.
    for runs in (4, 5):
        n = 3 * runs - 1
        holes = tuple((i, i + 1, 0, 128 * 256, 0) for i in range(2, n, 3))
        yield "paint", tuple(range(n)), (
            (0, n, 0, 230 * 256, -1472),
            (0, n, 143, 1024, 3072),
        ) + holes + ((1, n, 97, 200 * 256, 0),)
    yield "paint", (50,) * 24, (
        (0, 24, 100, 0, 512), (2, 14, 0, 50000, -600),
        (0, 24, 0, 0, 0), (0, 24, 128, 256, 0))


def main(path):
    trial = _load(path)
    names = label()
    assert type(names) is tuple and len(names) == 2
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in names)
    saved = []
    first = cases(1)
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        for name, payload in jobs.items():
            assert type(payload) is tuple and len(payload) == 3
            assert len(repr(payload)) < 2**20
            if seed == 2:
                assert payload != first[name]
            print(seed, name, "frames", len(payload[1]), "edits", len(payload[2]),
                  "frame updates", sum(hi - lo for lo, hi, *_ in payload[2]))
            saved.append((payload, _expected(payload)))
        assert jobs == cases(seed)
    saved.extend((job, _expected(job)) for job in _edge_jobs())
    replies = []
    for payload, expected in saved:
        for method in (trial.direct, trial.strong, trial.optimized, special):
            result = method(payload)
            assert type(result) is tuple and all(type(x) is int for x in result)
            assert result == expected, (method.__name__, payload, result, expected)
            replies.append((result, expected))
    assert all(got == want for got, want in reversed(replies))
    print("Checked", len(replies), "complete ordered results including exact types.")


if __name__ == "__main__":
    main(sys.argv[1])
