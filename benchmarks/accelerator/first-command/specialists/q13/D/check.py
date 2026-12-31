"""Check posted rates and quantities without evaluating large joins."""

import sys
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    from specialist import solve
finally:
    sys.path.pop(0)


def load_workload(path):
    spec = spec_from_file_location("ledger", path)
    if spec is None or spec.loader is None:
        raise ValueError("expected a workload file")
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def compare(workload, data, expected=None):
    before = tuple(data.items())
    actual = solve(data)
    assert tuple(data.items()) == before
    assert type(actual) is int
    reference = workload.direct(data)
    assert actual == reference, (actual, reference)
    if expected is not None:
        assert actual == expected
    return actual


def generated(workload):
    for seed in (0, 1, 14, 197, 305, -586, 2**32 - 1, 2**40 + 7):
        for n in range(25):
            data = workload.generate(seed, n)
            expected = compare(workload, data)
            if not n:
                assert expected == 0
                continue

            manifest, charges = data["manifest"], data["charges"]
            first, last = charges[0][0], charges[-1][0]
            count = last - first + 1
            assert all(row[0] == first + i for i, row in enumerate(manifest[:count]))
            assert all(a[0] <= b[0] for a, b in zip(charges, charges[1:]))
            # Changing the identifier base and reordering later lots
            # cannot alter any bill. Keep one leading lot per call.
            delta = 23500 - first
            lots = manifest[:count] + manifest[count:][::-1]
            moved = {
                "manifest": tuple((k + delta, a, b, c) for k, a, b, c in lots),
                "charges": tuple((k + delta, a, b, c) for k, a, b, c in charges),
            }
            compare(workload, moved, expected)


def examples(workload):
    a, b, c = 27351, 27352, 27353
    # Two identical all-empty lots both incur both postings.
    compare(workload, {
        "manifest": ((a, 4, 4, 0),) * 2,
        "charges": ((a, 600, 300, 0), (a, 4800, 3000, 0)),
    }, 8 * 3300)

    # A has 28 loaded, 10 empty and 13 chilled. B has five loaded
    # and nine empty. C uses its own crane for the final single box.
    lots = ((a, 12, 2, 6), (b, 8, 8, 0), (c, 1, 0, 0),
            (a, 10, 1, 3), (b, 6, 1, 0), (a, 4, 4, 0), (a, 12, 3, 4))
    fees = ((a, 800, 400, 0), (a, 5000, 3200, 0),
            (a, 0, 0, 2000), (a, -600, -250, 0),
            (b, 600, 300, 0), (b, 4800, 3000, 0), (c, 1000, 500, 0))
    cents = 205100 + 56700 + 1000
    compare(workload, {"manifest": lots, "charges": fees}, cents)

    # Each one-cent rate edit must affect just its own container class.
    for i, replacement, change in (
        (0, (a, 800, 401, 0), 10),
        (2, (a, 0, 0, 2001), 13),
        (3, (a, -601, -250, 0), -28),
        (6, (c, 1001, 500, 0), 1),
    ):
        changed = fees[:i] + (replacement,) + fees[i + 1:]
        compare(workload, {"manifest": lots, "charges": changed}, cents + change)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("supply workload.py as the only argument")
    workload = load_workload(sys.argv[1])
    generated(workload)
    examples(workload)
    print("ok")
