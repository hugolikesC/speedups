"""Check the booking reference against the ledger without using its projection."""

from collections import Counter
from workload import cases, project, special


def day_of(minute):
    calendar_day, clock = divmod(minute, 1440)
    return calendar_day + int(clock >= 4 * 60)


def decode(ticket):
    day, route = divmod(ticket, 10000)
    return (day,) + divmod(route, 100)


def reference(rows, tickets):
    answers = []
    for ticket in tickets:
        day, source, destination = decode(ticket)
        for i, row in enumerate(rows):
            if row[2] == source and row[3] == destination and day_of(row[0]) == day:
                answers.append(i)
                break
        else:
            answers.append(-1)
    return tuple(answers)


def compare(rows, tickets):
    for row in rows:
        code = project(row)
        assert type(code) is int
        assert decode(code) == (day_of(row[0]), row[2], row[3])
    answer = special(rows, tickets)
    assert type(answer) is tuple and all(type(i) is int for i in answer)
    assert answer == reference(rows, tickets)
    return answer


def validate(job, counts):
    assert type(job) is tuple and len(job) == 2
    rows, tickets = job
    assert type(rows) is type(tickets) is tuple
    assert 256 <= len(rows) <= 2048 and 12 <= len(tickets) <= 96
    assert len(rows) * len(tickets) <= 120000 and tuple(sorted(rows)) == rows
    assert len(set(tickets)) > 1 and all(type(k) is int for k in tickets)
    assert all(-(2**30) <= k < 2**30 for k in tickets)
    loads = {}
    sizes = Counter()
    for row in rows:
        assert type(row) is tuple and len(row) == 6
        assert all(type(x) is int and -(2**30) <= x < 2**30 for x in row)
        stamp, load, source, dest, sku, cases_sent = row
        assert 1 <= source <= 10 and 1 <= dest <= 10 and source != dest
        assert 100000 <= sku <= 999999 and 1 <= cases_sent <= 48
        details = stamp, source, dest
        assert loads.setdefault(load, details) == details
        sizes[load] += 1
    assert all(3 <= size <= 7 for size in sizes.values())
    days = Counter(day_of(stamp) for stamp, _, _ in loads.values())
    assert days == dict(enumerate(counts, 1))
    assert len({project(row) for row in rows}) < len(rows)
    answer = compare(rows, tickets)
    missing = [decode(k) for k, i in zip(tickets, answer) if i == -1]
    assert len(missing) == 1
    day, source, dest = missing[0]
    assert day == 4 and source != 1 and dest != 1
    assert compare(rows, tickets[::-1]) == answer[::-1]


def boundaries():
    # Same minute, changed route, duplicate lines, midnight and the 04:00 cutoff.
    rows = (
        (240, 1, 1, 2, 100011, 7),
        (240, 1, 1, 2, 100012, 2),
        (240, 2, 1, 3, 100011, 3),
        (240, 3, 4, 3, 100013, 9),
        (1440, 4, 2, 1, 100015, 1),
        (1679, 5, 3, 4, 100011, 6),
        (1680, 6, 3, 4, 100011, 2),
        (1700, 7, 1, 2, 100011, 3),
        (3120, 8, 99, 98, 100011, 6),
    )
    tickets = (10102, 10103, 10403, 10201, 10304, 20304, 20102, 39998, 10401, -1, 10102)
    assert compare(rows, tickets) == (0, 2, 3, 4, 5, 6, 7, 8, -1, -1, 0)
    assert compare(rows[::-1], (10102, 20102)) == (7, 1)
    assert compare((), (10102, 10102)) == (-1, -1)
    assert compare(rows, ()) == ()


def main():
    previous = None
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == cases(seed)
        validate(jobs["ordinary"], (12,) * 8)
        validate(jobs["adverse"], (12,) * 6 + (48, 56))
        routine, audit = jobs["ordinary"]
        surge, backlog = jobs["adverse"]
        assert tuple(r for r in surge if 1 in (r[2], r[3])) == routine
        assert backlog[:len(audit)] == audit
        for name, (rows, tickets) in jobs.items():
            if previous is not None:
                assert rows != previous[name][0] and tickets != previous[name][1]
            print(seed, name, len(rows), "rows", len(tickets), "requests")
        previous = jobs
    boundaries()
    print("All ledger, booking, type and boundary checks passed.")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    main()
