"""Independent arithmetic and calendar checks for parcel previews."""

from workload import cases, compute, special


def reference(row):
    mode, zone, mass, a, b, c, day, minute, sign, cover, value = row
    if mode == 0:
        size = (mass, a, b, c)
        for price, limits in ((350, (2000, 40, 30, 10)), (500, (10000, 60, 40, 30))):
            if all(x <= bound for x, bound in zip(size, limits)):
                freight = price + zone * 75
                break
        else:
            return (-1, -1, -1)
    else:
        weight_steps = -(-mass // 500)
        volume_steps = -(-(a * b * c) // 2500)
        rate = (40, 75)[mode - 1]
        start = ((400, 495, 590), (800, 960, 1120))[mode - 1][zone]
        freight = start + rate * max(weight_steps, volume_steps)

    extras = 150 if sign and mode else 0
    if cover:
        whole, rem = divmod(value, 100)
        extras += max(50, whole + int(rem != 0))

    # Step forward in calendar days, independently of the closed form.
    ahead = int(minute >= (780 if mode == 2 else 960))
    while (day + ahead) % 7 in (5, 6):
        ahead += 1
    remaining = 2 + zone if mode != 2 else (2 if zone == 2 else 1)
    while remaining:
        ahead += 1
        if (day + ahead) % 7 < 5:
            remaining -= 1
    return freight, extras, ahead


class Indexed:
    def __init__(self, row):
        self.data = row

    def __getitem__(self, index):
        assert type(index) is int and 0 <= index < 11
        return self.data[index]

    def _reject(self, *args):
        raise AssertionError("expected integer indexing only")

    __len__ = __eq__ = __hash__ = __iter__ = _reject


def exact(answer, expected):
    assert type(answer) is tuple and len(answer) == 3
    assert all(type(n) is int for n in answer)
    assert answer == expected


def verify(rows):
    replies = special(rows, ())
    assert type(replies) is tuple and len(replies) == len(rows)
    for row, reply in zip(rows, replies):
        expected = reference(row)
        exact(compute(row), expected)
        exact(compute(Indexed(row)), expected)
        exact(reply, expected)
    return replies


def generated(seed):
    jobs = cases(seed)
    assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
    for name, job in jobs.items():
        assert type(job) is tuple and len(job) == 2
        rows, requests = job
        assert type(rows) is tuple and 128 <= len(rows) <= 768
        assert type(requests) is tuple and requests == ()
        for row in rows:
            assert type(row) is tuple and len(row) == 11
            assert all(type(v) is int and -(2**30) <= v < 2**30 for v in row)
            mode, zone, mass, a, b, c, day, minute, sign, cover, value = row
            assert 0 <= mode <= 2 and 0 <= zone <= 2
            assert 1 <= mass <= 30000 and 100 >= a >= b >= c >= 1
            assert 0 <= day <= 6 and 0 <= minute < 1440
            assert sign in (0, 1) and cover in (0, 1) and 1 <= value <= 1000000
        answers = verify(rows)
        assert {r[0] for r in rows} == {0, 1, 2}
        assert any(v == (-1, -1, -1) for v in answers)
        assert any(r[0] == 0 and v[0] > 0 for r, v in zip(rows, answers))
        assert len(set(answers)) > 1
        assert verify(rows[::-1]) == answers[::-1]
        print(seed, name, len(rows))
    assert cases(seed) == jobs
    return jobs


def edges():
    sizes = ((1, 1, 1, 1), (500, 25, 10, 10), (501, 25, 10, 10),
             (500, 61, 41, 1), (2000, 40, 30, 10), (2001, 40, 30, 10),
             (2000, 41, 30, 10), (2000, 40, 31, 10), (2000, 40, 30, 11),
             (10000, 60, 40, 30), (10001, 60, 40, 30), (1, 61, 40, 30),
             (1, 60, 41, 30), (1, 60, 40, 31), (30000, 100, 100, 100))
    for day in range(7):
        for minute in (0, 779, 780, 959, 960, 1439):
            for service in range(3):
                for zone in range(3):
                    yield service, zone, 750, 32, 24, 8, day, minute, 0, 0, 1
    for size in sizes:
        for service in range(3):
            for value in (1, 5000, 5001, 1000000):
                yield (service, 1, *size, 4, 960, 1, 1, value)


def main():
    first, second = generated(1), generated(2)
    assert all(first[k][0] != second[k][0] for k in first)
    rows = tuple(edges())
    saved = verify(rows)
    verify(rows[:64] * 3)
    assert saved == tuple(reference(row) for row in rows)
    print("OK")


if __name__ == "__main__":
    main()
