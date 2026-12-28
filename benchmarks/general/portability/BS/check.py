"""Check room exports against a separate interval and duration reference."""

from workload import cases, compute, special


def reference(row):
    now, room, seats, opening, close, reset, count, *times = row
    head = now, room, seats
    if now not in range(opening, close):
        return head + (0, opening if now < opening else -1, 0)
    meetings = list(zip(times[::2], times[1::2]))[:count]
    for a, b in meetings:
        if now in range(a, b):
            return head + (1, b, 0)
        if now in range(b, b + reset):
            return head + (2, b + reset, 0)
    boundary = min([close] + [a for a, _ in meetings if a > now])
    # Try actual walk-in durations, including the room reset after each.
    minutes = 0
    for length in range(15, close - now + 1, 15):
        finish = now + length + reset
        if finish > close or any(a < finish and now < b + reset for a, b in meetings):
            break
        minutes = length
    return head + (4 if minutes else 3, boundary, minutes)


def valid(row):
    assert type(row) is tuple and len(row) == 19
    assert all(type(x) is int and -(1 << 30) <= x < (1 << 30) for x in row)
    now, code, seats, opening, close, reset, count, *times = row
    assert 0 <= now < 1440 and code > 0 and seats > 0
    assert 0 <= opening < close <= 1440 and reset >= 0 and 0 <= count <= 6
    cursor = opening
    for j in range(0, 2*count, 2):
        a, b = times[j:j+2]
        assert cursor <= a < b and b + reset <= close
        cursor = b + reset
    assert times[2*count:] == [-1] * (12 - 2*count)


def compare(rows):
    for row in rows:
        valid(row)
    expected = tuple(map(reference, rows))
    answers = tuple(map(compute, rows)), special(rows, ())
    for result in answers:
        assert type(result) is tuple and len(result) == len(expected)
        for row, got, want in zip(rows, result, expected):
            assert type(got) is tuple and all(type(x) is int for x in got)
            assert got == want, (row, got, want)
    return expected, answers


def edges():
    rows = []
    for reset, times in ((0, ()), (5, ()), (0, (15, 30, 30, 60, 60, 90)),
                         (10, (10, 24, 50, 80)), (3, (10, 18, 21, 26, 29, 33,
                                                     45, 50, 53, 65, 73, 87))):
        room = (101, 4, 10, 90, reset, len(times)//2) + times + (-1,) * (12-len(times))
        rows.extend((now,) + room for now in range(101))
    compare(())
    compare(tuple(rows[::-1] + rows))
    example = (550, 202, 8, 480, 1080, 10, 1, 600, 645) + (-1,) * 10
    assert compare((example,))[0] == ((550, 202, 8, 4, 600, 30),)


def main():
    saved = []
    previous = {}
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == cases(seed)
        for name, job in jobs.items():
            assert type(job) is tuple and len(job) == 2
            rows, requests = job
            assert type(rows) is tuple and 128 <= len(rows) <= 768
            assert type(requests) is tuple and not requests
            assert rows != previous.get(name)
            previous[name] = rows
            expected, replies = compare(rows)
            saved.append((expected, replies))
            minutes = range(465, 1126, 30) if name == "ordinary" else range(840, 1080, 10)
            roster = tuple(range(101, 113)) + tuple(range(201, 213))
            assert tuple(r[:2] for r in rows) == tuple((t, r) for t in minutes for r in roster)
            assert all(r[1:] == rows[i % 24][1:] for i, r in enumerate(rows))
            statuses = [a[3] for a in expected]
            assert {1, 2, 3, 4} <= set(statuses)
            if name == "ordinary":
                assert 0 in statuses
            else:
                assert all(row[6] == 6 for row in rows)
            print(seed, name, len(rows), "status counts", tuple(statuses.count(i) for i in range(5)))
    edges()
    assert all(answer == expected for expected, pair in saved for answer in pair)
    print("All room status checks passed.")


if __name__ == "__main__":
    main()
