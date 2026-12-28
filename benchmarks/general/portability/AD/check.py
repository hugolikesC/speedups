"""Check first occurrences independently of the layout generator."""

from collections import defaultdict

from workload import cases, project, special


def check_answers(rows, requests):
    codes = tuple(code for _, _, _, _, code, _, _ in rows)
    for row, code in zip(rows, codes):
        key = project(row)
        assert type(key) is int and key == code
    expected = []
    for wanted in requests:
        try:
            expected.append(codes.index(wanted))
        except ValueError:
            expected.append(-1)
    got = special(rows, requests)
    assert type(got) is tuple and all(type(i) is int for i in got)
    assert got == tuple(expected)
    return got


def check_edition(kind, rows, requests):
    assert type(rows) is tuple and 256 <= len(rows) <= 2048
    assert type(requests) is tuple and 12 <= len(requests) <= 96
    assert len(rows) * len(requests) <= 120000
    assert all(type(k) is int and -(1 << 30) <= k < (1 << 30) for k in requests)
    assert len(set(requests)) > 1
    membership = defaultdict(set)
    tiers = {}
    last_column, bottom, subject = -1, 0, 0
    for row in rows:
        assert type(row) is tuple and len(row) == 7
        assert all(type(v) is int and -(1 << 30) <= v < (1 << 30) for v in row)
        page, side, top, height, code, group, tier = row
        assert page >= 1 and side in (0, 1) and 0 <= top < top + height <= 32
        assert 0 <= tier <= 3 and height == 2 ** tier
        column = 2 * (page - 1) + side
        if group != subject:
            assert group == subject + 1 and column == last_column + 1
        if column == last_column:
            assert top == bottom
        else:
            assert column == last_column + 1 and top == 0
        assert group not in membership[code]
        membership[code].add(group)
        assert tiers.setdefault(code, tier) == tier
        last_column, bottom, subject = column, top + height, group

    assert subject == 16 and len(membership) == 256
    assert set(tiers.values()) == {0, 1, 2, 3}
    assert all(len(groups) == 2 ** tiers[k] for k, groups in membership.items())
    indices = check_answers(rows, requests)
    if kind == "ordinary":
        assert len(rows) == 480 and indices.count(-1) == 3
    else:
        assert len(rows) == 960 and indices.count(-1) == 24
        assert all(rows[i][5] >= 11 and rows[i][6] == 0 for i in indices if i >= 0)


def edges():
    # Two double-height listings for one advertiser, separated by a page.
    rows = ((1, 0, 0, 2, 42, 1, 1), (1, 0, 2, 1, 9, 1, 0),
            (1, 1, 0, 1, 8, 2, 0), (2, 0, 0, 2, 42, 3, 1),
            (2, 0, 2, 1, 15, 3, 0))
    wanted = (15, 42, -1, 42, 9, 1, 8, 15)
    saved = check_answers(rows, wanted)
    assert saved == (4, 0, -1, 0, 1, -1, 2, 4)
    changed = ((1, 0, 0, 1, 15, 1, 0),)
    assert check_answers(changed, wanted) == (0, -1, -1, -1, -1, -1, -1, 0)
    assert special(rows, wanted) == saved
    assert check_answers(rows, (77, 88, 77)) == (-1, -1, -1)


def main():
    previous = {}
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        for kind, job in jobs.items():
            assert type(job) is tuple and len(job) == 2
            check_edition(kind, *job)
            if previous:
                assert job[0] != previous[kind][0] and job[1] != previous[kind][1]
        assert jobs == cases(seed)
        previous = jobs
    edges()
    print("Directory layout and lookup checks passed")


if __name__ == "__main__":
    main()
