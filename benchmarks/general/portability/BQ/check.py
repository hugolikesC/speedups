"""Replay complete pages and independently check arrival and fare boundaries."""

from workload import cases, compute, special


def reference(row):
    route, stop, now, zones, express, closed, a, da, b, db = row
    candidates = [(minute + delay, minute) for minute, delay in ((a, da), (b, db))
                  if delay != -1 and minute + delay >= now]
    if closed or not candidates:
        return route, stop, 3 if closed else 2, -1, -1, -1
    due, schedule = min(candidates)
    cost = (225, 275, 325, 375)[zones]
    if express:
        cost += 75
    if schedule // 60 in (7, 8, 16, 17):
        cost += 40
    half = (cost + 1) // 2
    return route, stop, int(due - schedule >= 5), due - now, cost, half + (-half) % 5


def verify(rows, requests):
    assert type(rows) is tuple and 128 <= len(rows) <= 768
    assert type(requests) is tuple and not requests
    for row in rows:
        assert type(row) is tuple and len(row) == 10
        assert all(type(i) is int and -(1 << 30) <= i < (1 << 30) for i in row)
        assert row[0] > 0 and row[1] > 0 and 0 <= row[2] < 1440
        assert 0 <= row[3] <= 3 and row[4] in (0, 1) and row[5] in (0, 1)
        assert 0 <= row[6] < row[8] < 1440 and min(row[7], row[9]) >= -1
    expected = tuple(map(reference, rows))
    replies = tuple(map(compute, rows)), special(rows, requests)
    for reply in replies:
        assert type(reply) is tuple and len(reply) == len(rows)
        for row, actual, wanted in zip(rows, reply, expected):
            assert type(actual) is tuple and len(actual) == 6
            assert all(type(i) is int for i in actual)
            assert actual == wanted, (row, actual, wanted)
    return replies, expected


def boundaries():
    rows = []
    # (minutes since first slot, first delay, second delay, closure)
    situations = ((0, 0, 0, 0), (4, 4, 0, 0), (1, 5, 4, 0),
                  (1, 6, 0, 0), (2, 7, 0, 0), (0, -1, -1, 0),
                  (1, 0, 0, 0), (0, -1, 6, 0), (7, 0, 0, 0),
                  (0, 0, 0, 1), (0, -1, -1, 1), (3, 8, -1, 0))
    for a in (419, 420, 539, 540, 959, 960, 1079, 1080):
        for zones in range(4):
            for express in (0, 1):
                for age, da, db, closed in situations:
                    rows.append((18, 307, a + age, zones, express, closed, a, da, a + 6, db))
    return tuple(rows)


def main():
    example = (18, 307, 419, 2, 1, 0, 416, 7, 425, 0)
    assert compute(example) == (18, 307, 1, 4, 400, 200)
    saved = []
    previous = None
    for seed in (1, 2):
        data = cases(seed)
        assert type(data) is dict and tuple(data) == ("ordinary", "adverse")
        assert data == cases(seed)
        for name, (rows, requests) in data.items():
            if previous is not None:
                assert rows != previous[name][0]
            assert len(rows) == 12 * 48
            order = tuple((r[0], r[1]) for r in rows[:48])
            assert len(set(order)) == 48
            for i in range(12):
                page = rows[48*i:48*(i+1)]
                assert tuple((r[0], r[1]) for r in page) == order
                assert all(r[6] <= r[2] < r[8] and r[2] == rows[0][2] + 3*i for r in page)
            checked = verify(rows, requests)
            saved.append(checked)
            statuses = tuple(out[2] for out in checked[1])
            print(seed, name, tuple(statuses.count(code) for code in range(4)))
        previous = data
    edges = boundaries()
    saved.append(verify(edges, ()))
    verify(edges[::-1], ())
    for replies, expected in saved:
        assert all(reply == expected for reply in replies)
    print("Full pages, fare boundaries, reverse order and saved outputs passed.")


if __name__ == "__main__":
    main()
