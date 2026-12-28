"""Compare every lookup with a forward search of the raw ticket fields."""

from workload import cases, project, special


TARGETS = (5, 20, 60, 240, 1440)


def reference(rows, requests):
    out = []
    for key in requests:
        desk, lane = divmod(key, 10)
        tier, due = divmod(lane, 2)
        for i, (_, group, level, wait) in enumerate(rows):
            if group == desk and level == tier and (wait >= TARGETS[level]) == due:
                out.append(i)
                break
        else:
            out.append(-1)
    return tuple(out)


def compare(rows, requests):
    for row in rows:
        key = project(row)
        assert type(key) is int
        assert divmod(key, 2) == (5 * row[1] + row[2], int(row[3] >= TARGETS[row[2]]))
    got = special(rows, requests)
    assert type(got) is tuple and all(type(i) is int for i in got)
    assert got == reference(rows, requests)
    return got


def edges():
    rows = ((93, 11, 4, 1440), (93, 2, 4, 1440), (17, 11, 4, 1440),
            (21, 11, 4, 1439), (61, 0, 0, 5), (62, 0, 0, 4))
    keys = (119, 29, 118, 1, 0, 119, 120, -1)
    assert compare(rows, keys) == (0, 1, 3, 4, 5, 0, -1, -1)
    assert compare((), keys) == (-1,) * len(keys)
    assert compare(rows, ()) == ()
    assert compare(rows[::-1], (119, 0, 99)) == (3, 0, -1)
    # All possible lanes, including the exact minute of each deadline.
    matrix = tuple((10 * desk + tier * 2 + n, desk, tier, target - n)
                   for desk in range(12) for tier, target in enumerate(TARGETS)
                   for n in (0, 1))
    later = tuple((ticket + 120, desk, tier, age) for ticket, desk, tier, age in matrix)
    for start in (0, 60):
        q = tuple(range(start, start + 60))
        assert compare(matrix + later, q) == tuple(i ^ 1 for i in q)


def signed31(v):
    return type(v) is int and -(1 << 30) <= v < (1 << 30)


def main():
    edges()
    saved = []
    previous = None
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert cases(seed) == jobs
        for name, payload in jobs.items():
            assert type(payload) is tuple and len(payload) == 2
            rows, requests = payload
            assert type(rows) is type(requests) is tuple
            assert 256 <= len(rows) <= 2048 and 12 <= len(requests) <= 96
            assert len(rows) * len(requests) <= 120000
            assert len(set(requests)) >= 2 and all(map(signed31, requests))
            seen = {}
            last = 720
            for row in rows:
                assert type(row) is tuple and len(row) == 4 and all(map(signed31, row))
                ticket, desk, tier, age = row
                assert 0 <= desk < 12 and 0 <= tier < 5 and 0 <= age <= last
                last = age
                level, wait, groups = seen.setdefault(ticket, (tier, age, set()))
                assert (tier, age) == (level, wait) and desk not in groups
                groups.add(desk)
            overlap = sum(len(groups) > 1 for _, _, groups in seen.values())
            assert overlap == (144 if name == "ordinary" else 736)
            assert len({project(r) for r in rows}) < len(rows)
            got = compare(rows, requests)
            assert -1 in got and max(got) >= 0
            saved.append((got, reference(rows, requests)))
            if previous is not None:
                assert rows != previous[name][0]
            print(seed, name, "rows", len(rows), "requests", len(requests),
                  "missing", got.count(-1), "overlapping tickets", overlap)
        previous = jobs
    assert all(got == want for got, want in saved)
    print("Lookup, type, boundary and snapshot checks passed.")


if __name__ == "__main__":
    main()
