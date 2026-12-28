"""Check every half-hour of the proposed rental against the booked groups."""

from itertools import product

from workload import cases, compute, special


def window(group):
    amount, first, last, tier, distance = group
    if tier == 1:
        first -= 1
        last += 1
    elif tier == 2:
        first -= distance + 2
        last += distance + 2
    elif tier == 3:
        first -= distance + 6
        last += distance + 4
    return amount, first, last


def reference(row):
    need, start, stop = window(row[2:7])
    holds = window(row[7:12]), window(row[12:17])
    offer = need
    for tick in range(start, stop):
        used = sum(q for q, begin, end in holds if begin <= tick < end)
        offer = min(offer, max(0, row[0] - row[1] - used))
    return start, stop, offer, need - offer


def verify(rows):
    expect = tuple(map(reference, rows))
    for result in (tuple(map(compute, rows)), special(rows, ())):
        assert type(result) is tuple and result == expect
        for answer in result:
            assert type(answer) is tuple and len(answer) == 4
            assert all(type(value) is int for value in answer)
    reverse = tuple(reversed(rows))
    assert special(reverse, ()) == expect[::-1]
    swapped = tuple(r[:7] + r[12:] + r[7:12] for r in rows)
    assert tuple(map(compute, swapped)) == special(swapped, ()) == expect


def edges():
    base = (10, 0, 8, 10, 20, 0, 3)
    adjacent = base + (6, 9, 14, 0, 1, 4, 14, 20, 0, 2)
    overlap = base + (6, 9, 14, 0, 1, 4, 13, 20, 0, 2)
    outside = base + (6, 1, 10, 0, 1, 4, 20, 24, 0, 2)
    assert compute(adjacent) == (10, 20, 4, 4)
    assert compute(overlap) == (10, 20, 0, 8)
    assert compute(outside) == (10, 20, 8, 0)
    rows = [adjacent, overlap, outside, (10, 10) + adjacent[2:]]
    for t, u, v in product(range(4), repeat=3):
        for left in (2, 5, 10, 15, 25):
            rows.append((12, 3, 7, 5, 13, t, 4, 6, 0, 5, u, 2, 5, left, left + 7, v, 1))
    verify(tuple(rows))


def main():
    edges()
    saved = {}
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == cases(seed)
        for name, job in jobs.items():
            rows, requests = job
            assert type(job) is tuple and type(requests) is tuple and not requests
            assert type(rows) is tuple and 128 <= len(rows) <= 768
            assert rows != saved.get(name)
            assert all(type(r) is tuple and len(r) == 17 for r in rows)
            assert all(type(x) is int and -(1 << 30) <= x < (1 << 30)
                       for r in rows for x in r)
            for i in (5, 10, 15):
                assert {r[i] for r in rows} == {0, 1, 2, 3}
            for r in rows:
                assert 0 <= r[1] <= r[0]
                for i in (2, 7, 12):
                    assert r[i] > 0 and r[i+1] < r[i+2] and r[i+4] >= 0
            verify(rows)
            saved[name] = rows
    print("All rental availability checks passed.")


if __name__ == "__main__":
    main()
