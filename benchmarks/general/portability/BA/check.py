"""Independent, per-chair reconciliation and input contract checks."""

from workload import cases, compute, special


class Indexed:
    """Expose only reads at plain integer positions."""

    def __init__(self, values):
        self.values = values

    def __getitem__(self, i):
        assert type(i) is int and 0 <= i < 8
        return self.values[i]

    def __iter__(self):
        raise AssertionError("row iteration")


def reference(row):
    _, listed, delta, repair, wash, finish, cutoff, needed = row
    loaded = spare = held = 0
    for chair in range(listed + delta):
        damaged = chair < repair
        cleaning = repair <= chair < repair + wash
        if damaged or (cleaning and not 0 <= finish <= cutoff):
            held += 1
        elif loaded < needed:
            loaded += 1
        else:
            spare += 1
    return loaded, needed - loaded, spare, held


def exact(value, expected):
    assert type(value) is tuple and len(value) == 4
    assert all(type(n) is int for n in value)
    assert value == expected, (value, expected)


def verify(rows):
    answers = special(rows, ())
    assert type(answers) is tuple and len(answers) == len(rows)
    for row, answer in zip(rows, answers):
        expected = reference(row)
        exact(compute(row), expected)
        exact(compute(Indexed(row)), expected)
        exact(answer, expected)
        loaded, short, spare, held = answer
        assert loaded + short == row[7]
        assert loaded + spare + held == row[1] + row[2]
        assert not (short and spare)
    return answers


def edges():
    # Exact cutoff, one minute late, unknown, then a corrected early finish.
    rows = tuple((19, 24, -1, 2, 5, t, 120, 20) for t in (120, 121, -1, 119))
    assert verify(rows) == ((20, 0, 1, 2), (16, 4, 0, 7),
                            (16, 4, 0, 7), (20, 0, 1, 2))
    verify(((1, 0, 0, 0, 0, -1, 0, 0), (2, 4, -4, 0, 0, -1, 3, 8),
            (3, 4, 2, 6, 0, -1, 3, 0), (4, 1, 2, 0, 3, 0, 0, 3)))
    for present in range(6):
        cohort = tuple((1, 3, present - 3, repair, wash, finish, 1, demand)
                       for repair in range(present + 1)
                       for wash in range(present - repair + 1)
                       for finish in (-1, 0, 1, 2)
                       for demand in range(7))
        verify(cohort)


def main():
    edges()
    previous = {}
    for seed in (1, 2):
        samples = cases(seed)
        assert type(samples) is dict and tuple(samples) == ("ordinary", "adverse")
        assert samples == cases(seed)
        for name, job in samples.items():
            assert type(job) is tuple and len(job) == 2
            rows, requests = job
            assert type(rows) is tuple and 128 <= len(rows) <= 768
            assert type(requests) is tuple and not requests
            for row in rows:
                assert type(row) is tuple and len(row) == 8
                assert all(type(x) is int and -(1 << 30) <= x < 1 << 30 for x in row)
                cart, listed, delta, repair, wash, finish, cutoff, demand = row
                assert min(cart, listed, repair, wash, cutoff, demand) >= 0
                assert repair + wash <= listed + delta and finish >= -1
            answers = verify(rows)
            assert verify(rows[::-1]) == answers[::-1]
            assert any(r[2] for r in rows) and any(r[4] and r[5] == -1 for r in rows)
            assert any(r[4] and 0 <= r[5] <= r[6] for r in rows)
            assert any(r[4] and r[5] > r[6] for r in rows)
            assert any(a[1] for a in answers) and any(a[2] for a in answers)
            if name in previous:
                old_rows, old_answers = previous[name]
                assert old_rows != rows and old_answers != answers
                assert special(old_rows, ()) == old_answers
            previous[name] = rows, answers
            print(seed, name, len(rows))
    print("All checks passed.")


if __name__ == "__main__":
    main()
