"""Independent calendar block and booking revision checks."""

from itertools import product

from workload import cases, compute, special


def reference(row):
    event, _, room, day, start, duration, status, guests, seats, layout, screen, meal = row
    if status == 2:
        return event, 0, 0, 0, 0
    finish = start + duration
    overflow = 0
    if status == 1:
        start -= 15 * layout
        finish += 10 * layout
        if screen:
            start -= 10
        if meal:
            finish += 20
        overflow = max(0, guests - seats)
    # Find every intersected slot using the half-open interval rule.
    occupied = [slot + day * 96 for slot in range(-3, 196)
                if 15 * slot < finish and 15 * (slot + 1) > start]
    return event, room, occupied[0], occupied[-1] + 1, overflow


class Indexed:
    """Expose integer indexing only for the per-record check."""

    def __init__(self, row):
        self.row = row

    def __getitem__(self, i):
        assert type(i) is int and 0 <= i < 12
        return self.row[i]

    def __iter__(self):
        raise AssertionError("Unexpected iteration")


def check_stream(rows, requests):
    assert type(rows) is tuple and 128 <= len(rows) <= 768
    assert type(requests) is tuple and requests == ()
    expected = tuple(map(reference, rows))
    actual = special(rows, requests)
    assert type(actual) is tuple and len(actual) == len(rows)
    for row, baseline, wanted in zip(rows, actual, expected):
        assert type(row) is tuple and len(row) == 12
        assert all(type(x) is int and -(1 << 30) <= x < 1 << 30 for x in row)
        for reply in (compute(row), compute(Indexed(row)), baseline):
            assert type(reply) is tuple and len(reply) == 5
            assert all(type(x) is int for x in reply)
            assert reply == wanted, (row, reply, wanted)
    return actual, expected


def generated(seed):
    jobs = cases(seed)
    assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
    assert jobs == cases(seed)
    archive, feed = jobs["ordinary"][0], jobs["adverse"][0]
    assert archive == tuple(sorted(feed)) and archive != feed
    first, expected = check_stream(*jobs["ordinary"])
    check_stream(*jobs["adverse"])
    assert first == expected
    for rows in (archive, feed):
        latest = {}
        corrections = 0
        for row in rows:
            key, version = row[0], row[1]
            if key in latest:
                prev = latest[key]
                assert prev[1] + 1 == version and prev[6] != 2
                assert prev[2:] != row[2:]
                corrections += prev[2:6] != row[2:6] or prev[9:] != row[9:]
            else:
                assert version == 1 and row[6] == 0
            latest[key] = row
        assert len(latest) == 14 and corrections > 0
        assert all(28 <= row[1] <= 44 for row in latest.values())
    assert any(row[4] > 0 for row in first)
    print(seed, len(archive), "snapshots,", corrections, "corrections,",
          sum(row[6] == 2 for row in archive), "cancellations")
    return jobs


def main():
    one, two = generated(1), generated(2)
    assert all(one[key] != two[key] for key in one)
    rows = []
    for state, layout, screen, meal, guests, minute in product(
            range(3), range(3), range(2), range(2), (23, 24, 25), (0, 14, 15, 16, 1439)):
        rows.append((len(rows) + 1, 1, 3, 0, minute, 30, state, guests, 24, layout, screen, meal))
    saved, expected = check_stream(tuple(rows), ())
    check_stream(tuple(reversed(rows)), ())
    assert saved == expected
    print(len(rows), "boundary snapshots passed in both orders.")


if __name__ == "__main__":
    main()
