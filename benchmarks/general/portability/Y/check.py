"""Check fare quotes against enumeration of every shared service."""

import workload


class Indexed:
    """Reject whole-row operations. Only integer field lookups are allowed."""
    __slots__ = ("values",)
    __hash__ = None

    def __init__(self, values):
        self.values = values

    def __getitem__(self, i):
        assert type(i) is int and 0 <= i < 9
        return self.values[i]

    def __iter__(self):
        raise AssertionError("iteration")

    def __eq__(self, other):
        raise AssertionError("comparison")


def reference(row):
    _, first, a, _, second, b, minute, credit, paid = row
    peak = minute // 60 in (7, 8, 16, 17)
    offers = []
    for line in range(26):
        if not (first >> line & 1 and second >> line & 1):
            continue
        if line < 8:
            face = 0
        elif line < 16:
            face = 225
        elif line < 20:
            face = 150 + abs(a - b) * 50 + (25 if peak else 0)
        elif line < 24:
            face = 375 if peak else 325
        else:
            face = 900
        if line < 24:
            after_credit = face - min(face, credit)
            due = min(1200, paid + after_credit) - paid
        else:
            due = face
        offers.append((due, face, line))
    due, face, line = min(offers, default=(0, 0, -1))
    return line, face, due


def check(rows):
    expected = tuple(map(reference, rows))
    for answers in (tuple(map(workload.compute, rows)),
                    tuple(workload.compute(Indexed(row)) for row in rows),
                    workload.special(rows, ())):
        assert type(answers) is tuple and answers == expected
        assert all(type(x) is tuple and len(x) == 3 and
                   all(type(v) is int for v in x) for x in answers)
    return expected


def edge_rows():
    # Duplicated lines within each tier also test the line-number tie break.
    groups = (0x81, 0x8100, 0x90000, 0x900000, 0x3000000)
    for choices in range(32):
        mask = sum(g for i, g in enumerate(groups) if choices >> i & 1)
        for gap in range(8):
            for t in (419, 420, 539, 540, 959, 960, 1079, 1080):
                accounts = ((0, 0), (225, 225), (75, 1195), (0, 1200))
                credit, spent = accounts[(choices + gap + t) % 4]
                yield 12, mask | 2, 0, 99, mask | 4, gap, t, credit, spent
    for line in range(26):
        yield 73, 1 << line, 7, 88, 1 << line, 0, 721, 225, 1200


def main():
    old = workload.cases(1)
    retained = []
    for seed in (1, 2):
        jobs = workload.cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == workload.cases(seed)
        stops = {}
        for kind, pair in jobs.items():
            assert type(pair) is tuple and len(pair) == 2
            rows, requests = pair
            assert type(requests) is tuple and requests == ()
            assert type(rows) is tuple and 128 <= len(rows) <= 768
            assert seed == 1 or rows != old[kind][0]
            for r in rows:
                assert type(r) is tuple and len(r) == 9
                assert all(type(v) is int and -(1 << 30) <= v < (1 << 30) for v in r)
                assert r[0] != r[3] and 0 <= r[6] < 1440
                assert 0 <= r[7] <= 225 and r[7] <= r[8] <= 1200
                for stop, mask, zone in (r[:3], r[3:6]):
                    assert 0 < mask < 1 << 26 and 0 <= zone < 8
                    assert stops.setdefault(stop, (mask, zone)) == (mask, zone)
            answers = check(rows)
            retained.append((workload.special(*pair), answers))
            overlaps = sum((row[1] & row[4]).bit_count() > 1 for row in rows)
            totals = [sum(lo <= q[0] < hi for q in answers) for lo, hi in
                      ((-1, 0), (0, 8), (8, 16), (16, 20), (20, 24), (24, 26))]
            assert overlaps and (kind != "ordinary" or all(totals))
            print(seed, kind, len(rows), "rows,", overlaps, "overlaps, winners", totals)
    edges = tuple(edge_rows())
    for order in (edges, edges[::-1]):
        for start in range(0, len(order), 520):
            check(order[start:start + 520])
    mask = (1 << 8) | (1 << 16)
    example = (41, mask, 0, 45, mask, 1)
    assert workload.compute(example + (600, 75, 1100)) == (16, 200, 100)
    assert workload.compute(example + (480, 75, 1100)) == (8, 225, 100)
    assert all(answers == expected for answers, expected in retained)
    print("passed", len(edges), "edge rows in both orders")


if __name__ == "__main__":
    main()
