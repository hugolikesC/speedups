"""Check three static filter fixtures. Every timed trial uses one fixed order."""

from argparse import ArgumentParser
from itertools import combinations, permutations
from random import Random
from statistics import median
from time import process_time_ns

if __package__:
    from .cases import cases
else:
    from cases import cases


def rover(fix):
    x, y = fix["position_mm"]
    dx, dy = fix["velocity_mm_s"]
    return (x in range(50_000) and y in range(25_000),
            dx**2 + dy**2 < 6401,
            fix["solution"] == "fixed" and fix["h95_mm"] < 41)


def parcels(order):
    # Expand each order into units and convert centimetres to millimetres.
    grams = cubic_mm = 0
    enough = True
    for count, mass, a, b, c, on_hand in order["lines"]:
        if count > on_hand:
            enough = False
        for _ in range(count):
            grams += mass
            cubic_mm += (10*a) * (10*b) * (10*c)
    return grams <= 25_000, cubic_mm <= 80_000_000, enough


def spindle(frame):
    # Pairwise differences give n times the sum of squared deviations.
    samples = frame.samples
    energy = sum((x-y)**2 for x, y in combinations(samples, 2))
    assert len(samples) == 16 and all(0 <= x < 4096 for x in samples)
    return (frame.status % 4 == 0 and frame.jitter_us < 41,
            abs(frame.rpm_start - 1800) <= 40
            and frame.rpm_start - 12 <= frame.rpm_end <= frame.rpm_start + 12,
            4900 * len(samples)**2 <= energy <= 176400 * len(samples)**2)


def flags(predicates, item):
    bits = tuple(f(item) for f in predicates)
    assert len(bits) == 3 and all(type(b) is bool for b in bits)
    return bits


def boundaries(examples):
    _, tests, rows = examples[0]
    fix = dict(rows[0], position_mm=[0, 24999], velocity_mm_s=[80, 0],
               solution="fixed", h95_mm=40)
    assert all(flags(tests, fix))
    fix.update(position_mm=[50_000, 0], velocity_mm_s=[80, 1], h95_mm=41)
    assert not any(flags(tests, fix))

    _, tests, _ = examples[1]
    assert all(flags(tests, {"lines": [(2, 12_500, 40, 50, 20, 2)]}))
    assert not any(flags(tests, {"lines": [(2, 12_501, 40, 50, 21, 1)]}))

    _, tests, rows = examples[2]
    for rms in (69, 70, 420, 421):
        frame = rows[0]._replace(status=4, jitter_us=40, rpm_start=1760,
                                 rpm_end=1772, samples=(2048-rms, 2048+rms)*8)
        assert flags(tests, frame) == (True, True, 70 <= rms <= 420)
    assert flags(tests, frame._replace(status=5, rpm_end=1773)) == (False, False, False)


def check(seed, timing):
    start = process_time_ns()
    examples = cases(seed)
    setup_ms = (process_time_ns() - start) / 1e6
    assert type(examples) is list and len(examples) == 3
    boundaries(examples)
    references = [
        ("o-rover", rover, 3, lambda r: r["elapsed_ms"]),
        ("o-parcels", parcels, 3, lambda r: r["order"]),
        ("o-spindle", spindle, 4, lambda r: r.sequence),
    ]
    orders = list(permutations(range(3)))
    rng = Random(570)
    if timing:
        print(f"Generation CPU ms {setup_ms:.3f}")
    for (name, tests, rows), (label, oracle, count, identifier) in zip(examples, references):
        assert name == label and type(tests) is tuple and len(tests) == 3
        assert type(rows) is list and rows and len(rows) % count == 0
        assert len(set(map(id, rows))) == len(set(map(identifier, rows))) == len(rows)
        truths = [oracle(row) for row in rows]
        assert [flags(tests, row) for row in rows] == truths
        expected = [row for row, bits in zip(rows, truths) if all(bits)]
        print(name, len(rows), "rows,", len(expected), "matches")
        size = len(rows) // count
        for i in range(0, len(rows), size):
            counts = list(map(sum, zip(*truths[i:i+size])))
            print("  phase", i//size + 1, "pass counts", *counts)
            if name == "o-rover":
                assert counts[i//size] <= 9
                assert all(c >= 41 for j, c in enumerate(counts) if j != i//size)
        samples = {order: [] for order in orders}
        sequence = orders.copy()
        for trial in range(6 if timing else 1):
            rng.shuffle(sequence)
            for order in sequence:
                start = process_time_ns()
                i, j, k = order
                a, b, c = tests[i], tests[j], tests[k]
                result = [row for row in rows if a(row) and b(row) and c(row)]
                elapsed = process_time_ns() - start
                assert len(result) == len(expected)
                assert all(x is y for x, y in zip(result, expected))
                del result
                if trial:
                    samples[order].append(elapsed / 1e6)
        if timing:
            for order in orders:
                print(" ", "".join("ABC"[j] for j in order),
                      f"{median(samples[order]):.3f} ms CPU")

    for original, rebuilt in zip(examples, cases(seed)):
        assert original[0] == rebuilt[0] and original[2] == rebuilt[2]
        assert all(x is not y for x, y in zip(original[2], rebuilt[2]))
    print("References, boundaries, identities, replay and all six fixed orders passed.")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=11)
    parser.add_argument("--timings", action="store_true", help="Time all six fixed orders")
    options = parser.parse_args()
    check(options.seed, options.timings)
