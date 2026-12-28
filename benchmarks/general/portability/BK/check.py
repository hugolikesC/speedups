"""Independent print layout reference and boundary checks."""

from workload import cases, compute, special


class Indexed:
    """Expose only individual nonnegative integer subscripts."""

    def __init__(self, values):
        self.values = values

    def __getitem__(self, index):
        assert type(index) is int and 0 <= index < 14
        return self.values[index]

    def reject(self, *args):
        raise AssertionError("unsupported row access")

    __iter__ = __len__ = __eq__ = __bool__ = __hash__ = reject


def reference(ticket):
    proof, prefer, sw, sh, side, lead, tail, x, y, bleed, gap, notes, floor, qty = ticket
    w = sw - side - side
    h = sh - lead - tail
    plans = []
    for turn, (dx, dy) in enumerate(((x, y), (y, x))):
        if proof:
            for scale in range(1000, floor - 1, -1):
                if dx * scale <= w * 1000 and dy * scale <= (h - notes) * 1000:
                    plans.append((scale, (turn, 1, 1, scale, qty, 0)))
                    break
        else:
            bw = dx + 2 * bleed
            bh = dy + 2 * bleed
            if bw > w or bh > h:
                continue
            cols = 1 + (w - bw) // (bw + gap)
            rows = 1 + (h - bh) // (bh + gap)
            positions = cols * rows
            full, partial = divmod(qty, positions)
            sheets = full + int(partial > 0)
            unused = positions - partial if partial else 0
            plans.append((positions, (turn, cols, rows, 1000, sheets, unused)))
    if not plans:
        return (0,) * 6
    if prefer:
        return plans[0][1]
    return max(plans, key=lambda plan: plan[0])[1]


def check(rows, requests):
    assert type(requests) is tuple and not requests
    assert type(rows) is tuple and 128 <= len(rows) <= 768
    for row in rows:
        assert type(row) is tuple and len(row) == 14
        assert all(type(x) is int and -(2**30) <= x < 2**30 for x in row)
    expected = tuple(map(reference, rows))
    for answers in (tuple(map(compute, rows)),
                    tuple(compute(Indexed(row)) for row in rows),
                    special(rows, requests)):
        assert type(answers) is tuple and answers == expected
        assert all(type(a) is tuple and len(a) == 6 and
                   all(type(v) is int for v in a) for a in answers)
    return expected


def edges():
    run = (0, 0, 3000, 2100, 0, 0, 0, 700, 1000, 0, 0, 100, 600, 17)
    proof = (1, 1, 3000, 2100, 0, 0, 0, 2000, 3000, 0, 0, 100, 600, 2)
    border = (0, 0, 2000, 1000, 0, 0, 0, 900, 900, 25, 100, 0, 1000, 5)
    tests = (
        (run, (1, 3, 3, 1000, 2, 1)),
        ((0, 1) + run[2:], (0, 4, 2, 1000, 3, 7)),
        (proof, (0, 1, 1, 666, 2, 0)),
        ((1, 0) + proof[2:], (1, 1, 1, 1000, 2, 0)),
        (proof[:-2] + (667, 2), (1, 1, 1, 1000, 2, 0)),
        (proof[:-3] + (2100, 1, 2), (0,) * 6),
        (border, (0, 2, 1, 1000, 3, 1)),
        (border[:2] + (1999,) + border[3:], (0, 1, 1, 1000, 5, 0)),
        (border[:4] + (1000,) + border[5:], (0,) * 6),
        (border[:7] + (1500, 1500) + border[9:], (0,) * 6),
        (run[:7] + (1300, 2200) + run[9:], (1, 1, 1, 1000, 17, 0)),
    )
    rows = tuple(ticket for ticket, _ in tests) * 16
    assert check(rows, ()) == tuple(want for _, want in tests) * 16


def main():
    edges()
    former = None
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ('ordinary', 'adverse')
        assert cases(seed) == jobs
        for name, job in jobs.items():
            assert type(job) is tuple and len(job) == 2
            rows, requests = job
            assert {row[:2] for row in rows} == {(0, 0), (0, 1), (1, 0), (1, 1)}
            if former is not None:
                assert former[name] != job
            answers = check(rows, requests)
            assert check(rows[::-1], ()) == answers[::-1]
            changes = sum(reference((r[0], 1 - r[1]) + r[2:]) != a
                          for r, a in zip(rows, answers))
            assert changes > 0
            print(seed, name, len(rows), 'tickets,', changes, 'priority-sensitive')
        former = jobs
    print('All checks passed.')


if __name__ == '__main__':
    main()
