"""Independent full-answer and boundary checks for trial.py."""

import trial


def valid(value, depth=0):
    if type(value) is tuple:
        return depth < 12 and all(valid(v, depth + 1) for v in value)
    if type(value) is int:
        return value.bit_length() <= 256
    if type(value) is str:
        return value.isascii()
    return value is None or type(value) in (bytes, bool)


def oracle(kind, rows):
    if not rows:
        return None
    if kind == "audio":
        return max(map(abs, rows)), sum(v * v for v in rows)
    if kind == "jobs":
        # Each release plus its remaining work imposes one lower bound.
        remaining = total = sum(job[0] for job in rows)
        finish = total
        for length, release in rows:
            finish = max(finish, release + remaining)
            remaining -= length
        return total, finish
    covered = pixels = 0
    for mask, ink in rows:
        pixels = (pixels & ~mask) | (mask & ink)
        covered |= mask
    return covered, pixels


def compare(payload, saved):
    assert valid(payload) and len(repr(payload)) < 1 << 20
    kind, rows, spans = payload
    assert all(0 <= a <= b <= len(rows) for a, b in spans)
    expected = tuple(oracle(kind, rows[a:b]) for a, b in spans)
    for method in (trial.direct, trial.strong, trial.optimized):
        actual = method(payload)
        assert valid(actual) and len(repr(actual)) < 1 << 20
        assert actual == expected, (kind, method.__name__)
        saved.append((actual, expected))


def main():
    labels = trial.label()
    assert type(labels) is tuple and len(labels) == len(set(labels)) == 4
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in labels)
    saved = []
    first, second = trial.cases(1), trial.cases(2)
    for seed, cases in ((1, first), (2, second)):
        assert tuple(cases) == ("first", "second", "third", "adverse")
        assert cases == trial.cases(seed)
        for key, job in cases.items():
            assert first[key] != second[key]
            compare(job, saved)
            kind, rows, spans = job
            compare((kind, rows, spans[::-1]), saved)

    # Observe ties, empty spans, adjacent groups, a long bridging interval,
    # unaligned tails and both orders of noncommuting operations.
    full = (1 << 128) - 1
    for kind, rows in (
        ("audio", tuple((-1) ** i * (i - 37) for i in range(99))),
        ("jobs", tuple((i % 5 + 1, (43 * i) % 107) for i in range(99))),
        ("paint", tuple((full if i % 11 == 0 else 1 << i, i * 37) for i in range(99))),
    ):
        for n in (0, 1, 31, 32, 33, 63, 64, 65, 99):
            ends = sorted({x for x in (0, 1, 7, 31, 32, 33, 63, 64, 65, n - 1, n)
                           if 0 <= x <= n})
            ranges = tuple((a, b) for a in ends for b in ends if a <= b)
            for requests in ((), ((0, n),), ((0, n),) * 3, ranges, ranges[::-1]):
                compare((kind, rows[:n], requests), saved)

    for actual, expected in saved:
        assert actual == expected
    print("OK", len(saved), "complete replies")


if __name__ == "__main__":
    main()
