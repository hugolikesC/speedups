"""Independent route enumeration and fare checks."""

from workload import cases, compute, special


class IndexOnly:
    def __init__(self, values):
        self.values = values

    def __getitem__(self, index):
        assert type(index) is int and 0 <= index < 9
        return self.values[index]

    def forbidden(self, *args):
        raise AssertionError("Only individual field reads are allowed")

    __bool__ = __len__ = __iter__ = __eq__ = __hash__ = forbidden


def reference(row):
    a, b, minute, day, prefer, reduced, card, paid, tap = row
    if a == b:
        return 0, 0, 0, minute, 0, 0
    corridor = range(min(a, b), max(a, b) + 1)
    hubs = range(0, 25, 3)
    express = prefer and a in hubs and b in hubs
    calls = [s for s in corridor if not express or s in hubs]
    dwells = len(calls) - 2
    travel = sum(2 for _ in corridor[1:]) + dwells
    zones = len({s // 5 for s in corridor})

    cents = (200, 260, 320, 380, 440)[zones - 1]
    if day in range(5) and minute // 60 in (7, 8, 16, 17):
        cents += 40
    cents //= 1 + reduced
    if card:
        if tap != -1 and minute in range(tap, tap + 90):
            cents = 0
        cents = min(paid + cents, (840, 420)[reduced]) - paid
    return 2 if express else 1, dwells, travel, minute + travel, zones, cents


def check(rows):
    assert type(rows) is tuple and 128 <= len(rows) <= 768
    for row in rows:
        assert type(row) is tuple and len(row) == 9
        assert all(type(v) is int and -(1 << 30) <= v < 1 << 30 for v in row)
        a, b, minute, day, prefer, reduced, card, paid, tap = row
        assert 0 <= a <= 24 and 0 <= b <= 24 and 0 <= minute < 1440
        assert 0 <= day <= 6 and all(x in (0, 1) for x in (prefer, reduced, card))
        assert 0 <= paid <= (840, 420)[reduced] and -1 <= tap <= minute
    expected = tuple(map(reference, rows))
    saved = special(rows, ())
    for answers in (saved, tuple(map(compute, rows)),
                    tuple(compute(IndexOnly(row)) for row in rows)):
        assert type(answers) is tuple and answers == expected
        for answer in answers:
            assert type(answer) is tuple and len(answer) == 6
            assert all(type(x) is int for x in answer)
    assert special(rows[::-1], ()) == expected[::-1]
    assert saved == expected


def main():
    previous = {}
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ('ordinary', 'adverse')
        assert jobs == cases(seed)
        for name, job in jobs.items():
            assert type(job) is tuple and len(job) == 2
            rows, requests = job
            assert type(requests) is tuple and requests == ()
            assert rows != previous.get(name)
            check(rows)
            previous[name] = rows

    for prefer in (0, 1):
        check(tuple((a, b, 510, 1, prefer, 0, 1, 0, -1)
                    for a in range(25) for b in range(25)))
    check(tuple((24, 3, m, d, 1, reduced, card, paid // (1 + reduced), tap)
                for m in (419, 420, 539, 540, 959, 960, 1079, 1080, 1439)
                for d in (0, 4, 5, 6)
                for reduced in (0, 1) for card in (0, 1)
                for paid, tap in ((0, -1), (200, m - 89), (780, m - 90), (840, m - 91))))
    assert compute((3, 12, 480, 1, 1, 0, 1, 780, 390)) == (2, 2, 20, 500, 3, 60)
    assert compute((0, 1, 0, 5, 0, 0, 1, 0, -1)) == (1, 0, 2, 2, 1, 200)
    print('Both seeds and all route, fare, field-access and ordering checks passed.')


if __name__ == '__main__':
    main()
