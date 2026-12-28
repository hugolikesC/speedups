"""Differential tests using occupied intervals and minute-by-minute shifts."""

from workload import cases, compute, special


class Indexed:
    __slots__ = ("data",)
    __hash__ = None

    def __init__(self, data):
        self.data = data

    def __getitem__(self, key):
        assert type(key) is int and 0 <= key < 11
        return self.data[key]

    def __iter__(self):
        raise AssertionError("row iteration")

    def __eq__(self, other):
        raise AssertionError("row comparison")


def occupied(event):
    rooms, start, end, tier, people = event
    assert 0 < rooms < 256 and 0 <= start < end and 0 <= tier < 4
    assert 1 <= people <= 25 * rooms.bit_count()
    if tier == 0:
        return start, end
    if tier == 1:
        return start - 10, end + 5
    prep, reset = (20, 15) if tier == 2 else (45, 30)
    for _ in range(25, people, 25):
        prep += 5
    for _ in range(50, people, 50):
        reset += 5
    return start - prep, end + reset


def reference(row):
    left, right = occupied(row[:5])
    first, last = occupied(row[5:10])
    shared = any(row[0] & (1 << i) and row[5] & (1 << i) for i in range(8))
    wait = 0
    while shared and first + wait < right and last + wait > left:
        wait += 1
    if wait == 0:
        return (0, 0)
    return (2 if wait > row[10] else 1, wait)


def compare(rows):
    expected = tuple(reference(row) for row in rows)
    direct = special(rows, ())
    assert type(direct) is tuple and len(direct) == len(rows)
    for row, batch, wanted in zip(rows, direct, expected):
        for result in (compute(row), compute(Indexed(row)), batch):
            assert type(result) is tuple and len(result) == 2
            assert all(type(v) is int for v in result)
            assert result == wanted, (row, result, wanted)
    return expected


def boundaries():
    fixed = (7, 600, 660, 3, 51)
    rows = tuple(fixed + rest for rest in (
        (8, 610, 650, 0, 12, 0),
        (3, 480, 530, 2, 26, 0),
        (3, 481, 531, 2, 26, 238),
        (3, 719, 750, 2, 26, 0),
        (3, 719, 750, 2, 26, 1),
        (3, 720, 751, 2, 26, 0)))
    assert compare(rows) == ((0, 0), (0, 0), (2, 239), (2, 1), (1, 1), (0, 0))
    variations = tuple((15, 540, 600, a, n, 12, x, x + 30, b, m, 60)
                       for a in range(4) for b in range(4)
                       for n in (1, 25, 26, 50, 51, 100)
                       for m in (1, 25, 26, 50)
                       for x in (430, 510, 600, 610, 675))
    compare(variations)
    return len(rows) + len(variations)


def main():
    first = cases(1)
    total = 0
    for seed in (1, 2):
        jobs = cases(seed)
        assert jobs == cases(seed) and tuple(jobs) == ("ordinary", "adverse")
        outcomes = set()
        for name, pair in jobs.items():
            assert type(pair) is tuple and len(pair) == 2
            rows, requests = pair
            assert type(requests) is tuple and requests == ()
            assert type(rows) is tuple and 128 <= len(rows) <= 768
            assert (pair == first[name]) == (seed == 1)
            for row in rows:
                assert type(row) is tuple and len(row) == 11
                assert all(type(v) is int and -(1 << 30) <= v < (1 << 30) for v in row)
                assert row[10] >= 0
            # The fixed bookings in a day must also fit one another.
            for offset in range(0, len(rows), 27):
                day = [r[:5] for r in rows[offset:offset + 9]]
                for i, fixed in enumerate(day):
                    for other in day[:i]:
                        assert reference(fixed + other + (0,)) == (0, 0)
            expected = compare(rows)
            statuses = {status for status, _ in expected}
            assert len(statuses) >= 2
            outcomes.update(statuses)
            total += len(rows)
        assert outcomes == {0, 1, 2}
    print(total, "generated comparisons and", boundaries(), "boundary cases passed")


if __name__ == "__main__":
    main()
