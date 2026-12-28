"""Standalone checks against a chronological interpretation of the scans."""

from workload import cases, compute, special


class Fields:
    """Expose only individual integer reads to the page computation."""
    __slots__ = ("data",)
    __iter__ = None

    def __init__(self, row):
        self.data = row

    def __getitem__(self, i):
        assert type(i) is int and 0 <= i < 12
        return self.data[i]


def reference(row):
    ref, now, opening, closing = row[:4]
    last, status = max(zip(row[4:], (1, 2, 3, 4, 5, 6, 7, 9)))
    if status in (7, 9):
        if status == 7 and row[9]:
            status = 8
        return ref, status, last, 0, 0, 0
    if status == 6:
        opening, closing = last, last + 48 * 60
        if closing < now:
            status = 10
    elif row[8]:
        retry_day = row[8] - row[8] % 1440 + 1440
        day, unused = divmod(opening, 1440)
        opening, closing = (retry_day + t - day * 1440 for t in (opening, closing))
    return ref, status, last, opening, closing, max(0, now - closing)


def verify(rows, requests):
    assert type(requests) is tuple and not requests
    assert type(rows) is tuple and 128 <= len(rows) <= 768
    expected = []
    for row in rows:
        assert type(row) is tuple and len(row) == 12
        assert all(type(x) is int and 0 <= x < 2**30 for x in row)
        assert row[0] and row[2] < row[3] and row[4] and max(row[4:]) <= row[1]
        assert not (row[10] and row[11])
        expected.append(reference(row))
    expected = tuple(expected)
    replies = special(rows, requests)
    variants = (replies, tuple(map(compute, rows)),
                tuple(compute(Fields(row)) for row in rows))
    for pages in variants:
        assert type(pages) is tuple and pages == expected
        for page in pages:
            assert type(page) is tuple and len(page) == 6
            assert all(type(x) is int for x in page)
    return replies, expected


def boundaries():
    # Appointment 08:00 through 10:00 on day 1. Retry after a day 2 miss.
    def snapshot(now, *scans):
        return (123, now, 1920, 2040, 300) + scans + (0,) * (7 - len(scans))

    intake = (710, 1700)
    failed = intake + (1800, 2900)
    locker = failed + (3200,)
    rows = (
        snapshot(300), snapshot(1000, 710), snapshot(1750, *intake),
        snapshot(2040, *intake, 1800), snapshot(2041, *intake, 1800),
        snapshot(2900, *failed), snapshot(4800, *intake, 4700, 2900),
        snapshot(6080, *locker), snapshot(6081, *locker),
        snapshot(2020, *intake, 1800, 0, 0, 2020),
        snapshot(6080, *locker, 6080), snapshot(6200, *locker, 0, 6100),
        snapshot(1950, *intake, 1950, 1950),
    )
    assert compute(rows[4]) == (123, 4, 1800, 1920, 2040, 1)
    assert compute(rows[5]) == (123, 5, 2900, 4800, 4920, 0)
    assert compute(rows[6]) == (123, 4, 4700, 4800, 4920, 0)
    assert compute(rows[7]) == (123, 6, 3200, 3200, 6080, 0)
    assert compute(rows[8]) == (123, 10, 3200, 3200, 6080, 1)
    pages, _ = verify((rows + rows[::-1]) * 5, ())
    assert {page[1] for page in pages} == set(range(1, 11))


def main():
    boundaries()
    saved = []
    for seed in (1, 2):
        jobs = cases(seed)
        assert list(jobs) == ["ordinary", "adverse"]
        for name, payload in jobs.items():
            assert type(payload) is tuple and len(payload) == 2
            assert len({row[0] for row in payload[0]}) == len(payload[0])
            pages, expected = verify(*payload)
            saved.append((pages, expected))
            statuses = sorted({page[1] for page in pages})
            assert len(statuses) >= 4
            print(seed, name, len(pages), statuses)
        assert all(row[8] for row in jobs["adverse"][0])
        assert cases(seed) == jobs
        if seed == 1:
            first = jobs
        else:
            assert all(first[key] != jobs[key] for key in jobs)
    assert all(pages == expected for pages, expected in saved)
    print("All page checks passed.")


if __name__ == "__main__":
    main()
