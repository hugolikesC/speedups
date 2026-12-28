"""Differential checks on two reviewed modules and constructed edge cases."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import sys

from improved import improved


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def verify(label, answer, expected):
    assert type(answer) is tuple and len(answer) == len(expected), label
    for i, (actual, ref) in enumerate(zip(answer, expected)):
        assert type(actual) is tuple and len(actual) == len(ref), (label, i)
        for j, (a, b) in enumerate(zip(actual, ref)):
            assert type(a) is type(b) and a == b, (label, i, j, a, b)


def row_slots(answer):
    # Count positions in distinct row objects reachable in the final reply.
    seen = []
    total = 0
    for row in answer:
        if not any(row is old for old in seen):
            seen.append(row)
            total += len(row)
    return total


def main(trial, challenge):
    methods = (trial.direct, trial.strong, trial.optimized, challenge.competitor, improved)
    saved = []
    jobs = 0
    print("Distinct output row slots in method order")
    print("direct  strong  optimized  competitor  improved")

    def compare(label, payload, *, report=False, retain=False):
        nonlocal jobs
        jobs += 1
        expected = trial.direct(payload)
        results = []
        for method in methods:
            result = method(payload)
            verify((label, method.__name__), result, expected)
            results.append(result)
            if retain:
                saved.append((label, result, expected))
        if report:
            print(label, *(row_slots(x) for x in results))
        return results[-1]

    for seed in (1, 2):
        for case, payload in trial.cases(seed).items():
            compare((seed, case), payload, report=True, retain=True)

    catalogs = (
        ("kits", ((1, 3), (7,), (2, 8, 4))),
        ("rgb", (b"\x00\x00\x00", b"\x11\x22\xaa", b"\xff\xff\xff")),
        ("notices", ((), ("a",), ("b", "c"))),
    )
    all_rows = tuple(row for n in range(7) for row in product(range(3), repeat=n))
    for tag, records in catalogs:
        compare((tag, "empty records"), (tag, (), ((), (), ())))
        compare((tag, "no rows"), (tag, records, ()))
        compare((tag, "one ID"), (tag, records[:1], ((), (0,), (0, 0), (0,) * 25)))
        compare((tag, "one mixed row"), (tag, records, ((1, 0, 1),)))
        compare((tag, "exhaustive"), (tag, records, all_rows))
        compare((tag, "reversed"), (tag, records[::-1], all_rows[::-1]))

    # Different catalog records can give exactly the same immutable answer.
    collapsed = (
        ("kits", ((10, 5), (15,), (5, 5, 5))),
        ("notices", (("late", "bus"), ("late bus",), ("late", "bus"))),
        ("rgb", (b"\x1f\x2a\x30",) * 3),
    )
    varied = tuple(tuple((i + j) % 3 for j in range((97, 128)[i % 2]))
                   for i in range(18))
    for tag, records in collapsed:
        out = compare((tag, "one value"), (tag, records, varied),
                      report=True, retain=True)
        assert out[0] is out[2] and out[1] is out[3]
    compare("new values", ("kits", catalogs[0][1], varied), retain=True)

    # Two mixed templates recur with independent second IDs.
    left = (0, 1, 2, 0) * 32
    right = (0, 2, 1, 0) * 32
    patterns = (left, right, left, tuple(list(right))) * 6
    out = compare("mixed templates", ("kits", catalogs[0][1], patterns),
                  report=True, retain=True)
    assert out[0] is out[2] and out[1] is out[3]

    # Constant to mixed and back with equal endpoints and a hidden edit.
    flat = (1,) * 129
    x = flat[:-3] + (0, 1, 1)
    y = flat[:-3] + (2, 1, 1)
    crowded = (x, y) * 12
    compare("slot collisions", ("kits", catalogs[0][1], crowded), report=True)
    compare("changing shape", ("kits", catalogs[0][1],
                               (flat, x, y, flat, flat[:-1], x, (), (2,), y)))

    # Large distinct integer objects test equality beyond small interned IDs.
    records = tuple((i, i + 2) for i in range(600))
    same = tuple(int("513") for _ in range(300))
    mixed = (513, 472, 513, 258) * 50
    sparse = (same, mixed, tuple(list(same)), mixed, same[:-1], (472,), ())
    compare("sparse requests", ("kits", records, sparse), report=True, retain=True)
    compare("changed sparse records", ("kits", records[::-1], sparse))

    for label, result, expected in saved:
        verify(("retained", label), result, expected)
    print(jobs, "jobs passed with all five methods")
    print(len(saved), "saved replies rechecked")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Supply the original trial module and the competitor module")
    main(load("original", sys.argv[1]), load("challenger", sys.argv[2]))
