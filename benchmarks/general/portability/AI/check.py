"""Differential checks for the catalog planner."""

from fractions import Fraction

from workload import cases, compute, special


def reference(row):
    _, _, chosen, w, h, turns, edit, proof, local, _ = row
    if chosen == 0:
        return 0, 0, 0
    if turns in (1, 3):
        w, h = h, w
    scale = min(Fraction(1), Fraction(1600, w), Fraction(1200, h))
    rectangle = tuple(max(1, int(x * scale + Fraction(1, 2))) for x in (w, h))
    action = 1 if proof == edit else 3 - local
    return (action,) + rectangle


class Indexed:
    """Reject access other than direct integer indexing in compute."""
    __hash__ = None

    def __init__(self, row):
        self.row = row

    def __getitem__(self, i):
        assert type(i) is int and 0 <= i < 10
        return self.row[i]

    def __iter__(self):
        raise AssertionError("unexpected row iteration")

    def __eq__(self, other):
        raise AssertionError("unexpected row comparison")


def check(rows, requests):
    assert type(rows) is type(requests) is tuple and requests == ()
    assert 128 <= len(rows) <= 768
    for row in rows:
        assert type(row) is tuple and len(row) == 10
        assert all(type(x) is int and 0 <= x < 2**30 for x in row)
    expected = tuple(map(reference, rows))
    for result in (tuple(map(compute, rows)), tuple(compute(Indexed(r)) for r in rows),
                   special(rows, requests)):
        assert type(result) is tuple and result == expected
        for answer in result:
            assert type(answer) is tuple and len(answer) == 3
            assert all(type(x) is int for x in answer)
    return expected


def main():
    first = cases(1)
    second = cases(2)
    for seed, jobs in ((1, first), (2, second)):
        assert list(jobs) == ["ordinary", "adverse"]
        assert jobs == cases(seed)
        for key, payload in jobs.items():
            assert first[key] != second[key]
            results = check(*payload)
            print(seed, key, tuple(sum(a[0] == k for a in results) for k in range(4)))
        picks, _ = jobs["ordinary"]
        all_frames, _ = jobs["adverse"]
        assert len(picks) == len(all_frames) == 512
        assert all(sum(r[2] for r in picks[i:i + 16]) == 1 for i in range(0, 512, 16))
        assert all(a[:2] + (1,) + a[3:] == b for a, b in zip(picks, all_frames))

    sizes = ((1, 1), (1600, 1200), (1200, 1600), (3200, 5), (5, 2400),
             (1, 9000), (9000, 1), (1601, 1201), (1280, 720))
    rows = tuple((i + 1, 1, chosen, w, h, turn, 3, proof, local, 0)
                 for i, (w, h) in enumerate(sizes) for turn in range(4)
                 for chosen in (0, 1) for proof in (0, 2, 3) for local in (0, 1))
    check(rows, ())
    check(tuple(reversed(rows)), ())
    assert compute((1, 1, 1, 3200, 5, 0, 3, 2, 1, 0)) == (2, 1600, 3)
    assert compute((1, 1, 1, 3200, 5, 1, 3, 3, 0, 0)) == (1, 2, 1200)
    print("Passed catalog and boundary checks.")


if __name__ == "__main__":
    main()
