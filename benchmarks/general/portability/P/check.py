"""Verify complete opening checklists with an independent calendar scan."""

import workload as app


def lookup(rows, code):
    # Decode the checklist and compare raw coordinates, without projecting rows.
    day, address = divmod(code, 10000)
    building, room = divmod(address, 1000)
    low, high = day * 1440, (day + 1) * 1440
    for i, (start, site, door, _, _, _) in enumerate(rows):
        if site == building and door == room and low <= start < high:
            return i
    return -1


def check_answers(rows, requests):
    expected = tuple(lookup(rows, key) for key in requests)
    for row in rows:
        key = app.project(row)
        assert type(key) is int
        day, location = divmod(key, 10000)
        assert day * 1440 <= row[0] < (day + 1) * 1440
        assert divmod(location, 1000) == row[1:3]
    got = app.special(rows, requests)
    assert type(got) is tuple and all(type(i) is int for i in got)
    assert got == expected
    return got


def edges():
    rows = ((480, 1, 101, 60, 5, 1), (480, 2, 101, 60, 6, 2),
            (720, 1, 101, 60, 4, 2), (1410, 3, 204, 30, 8, 1),
            (1440, 3, 204, 30, 3, 0), (1500, 1, 101, 45, 2, 0))
    keys = (13204, 1101, 2101, 1201, 1101, 3204, 11101, -1, 13204)
    saved = check_answers(rows, keys)
    assert saved == (4, 0, 1, -1, 0, 3, 5, -1, 4)
    assert check_answers(rows, ()) == ()
    assert check_answers((), (1101, 1101)) == (-1, -1)
    assert check_answers(rows[2:], (1101, 2101, 1101)) == (0, -1, 0)
    assert saved == app.special(rows, keys)


def inspect(rows, requests, days):
    assert type(rows) is type(requests) is tuple
    assert 256 <= len(rows) <= 2048 and 12 <= len(requests) <= 96
    assert len(rows) * len(requests) <= 120000
    assert all(type(x) is int and -(1 << 30) <= x < (1 << 30) for x in requests)
    assert rows == tuple(sorted(rows))
    assert 1 < len(set(requests)) < len(requests)
    ends, counts = {}, {}
    for row in rows:
        assert type(row) is tuple and len(row) == 6
        assert all(type(x) is int and -(1 << 30) <= x < (1 << 30) for x in row)
        start, site, room, duration, people, layout = row
        day, clock = divmod(start, 1440)
        floor, door = divmod(room, 100)
        assert 0 <= day < days and 1 <= site <= 3
        assert floor in (1, 2) and 1 <= door <= 4
        assert 2 <= people <= (8, 12, 16, 24)[door - 1] and 0 <= layout <= 2
        assert 0 < duration and clock + duration <= 1440
        assert start >= ends.get((site, room), 0)
        ends[site, room] = start + duration
        code = app.project(row)
        counts[code] = counts.get(code, 0) + 1
    assert len(counts) == days * 21
    for code, n in counts.items():
        low, high = (3, 4) if code // 10000 < 5 else (8, 12)
        assert low <= n <= high
    answers = check_answers(rows, requests)
    assert -1 in answers and any(i >= 0 for i in answers)
    for day in range(days):
        batch = [key for key in requests if key // 10000 == day]
        buildings = {key // 1000 % 10 for key in batch}
        assert buildings <= {1, 2, 3} and len(buildings) == (1 if day < 5 else 3)
        assert len(set(batch)) == 8 * len(buildings) == len(batch) - 1
        assert batch[-1] in batch[:-1]
        for site in (1, 2, 3):
            rooms = {k % 1000 for k in batch if k // 1000 % 10 == site}
            if site in buildings:
                assert rooms == {101, 102, 103, 104, 201, 202, 203, 204}
            assert sum(k // 1000 == day * 10 + site for k in counts) == 7
        assert len(set(batch) - counts.keys()) == len(buildings)
    return len(rows), len(requests), answers.count(-1)


def main():
    if not __debug__:
        raise RuntimeError("Run without -O")
    edges()
    previous = None
    print("seed case rows requests missing")
    for seed in (1, 2):
        cases = app.cases(seed)
        assert type(cases) is dict and tuple(cases) == ("ordinary", "adverse")
        for name, payload in cases.items():
            assert type(payload) is tuple and len(payload) == 2
            if previous:
                assert all(x != y for x, y in zip(previous[name], payload))
            print(seed, name, *inspect(*payload, 5 if name == "ordinary" else 7))
        for prefix, extended in zip(cases["ordinary"], cases["adverse"]):
            assert prefix == extended[:len(prefix)]
        assert cases == app.cases(seed)
        previous = cases


if __name__ == "__main__":
    main()
