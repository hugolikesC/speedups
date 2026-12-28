"""Independent scheduling checks for both generated streams and boundary cases."""

from workload import cases, compute, special


def reference(row):
    (_, priority, mode, now, ready, due, quantity, finished, seconds,
     cycle, capacity, pitch) = row
    if quantity == finished:
        return (3, 0, 0, 0)

    # Simulate each outstanding unit. Charge a rack when its first part enters.
    for position in range(quantity - finished):
        if mode == 0:
            seconds += cycle
        elif mode == 1:
            if position % capacity == 0:
                seconds += cycle
        else:
            seconds += pitch if position else cycle
    whole, remainder = divmod(seconds, 60)
    duration = whole + int(remainder != 0)
    earliest = max(ready, now)
    slack = due - (earliest + duration)
    urgency = 2 if slack >= 30 else 1 if slack > 0 else 0
    return min(2 - priority, urgency), duration, due - duration, slack


class Indexed:
    """Expose only positive and zero field indices."""

    def __init__(self, data):
        self.data = data

    def __getitem__(self, i):
        assert type(i) is int and 0 <= i < 12
        return self.data[i]

    def __iter__(self):
        raise AssertionError("row iteration")


def exact(answer, expected):
    assert type(answer) is tuple and all(type(x) is int for x in answer)
    assert answer == expected, (answer, expected)


def verify(rows, requests):
    expected = tuple(map(reference, rows))
    result = special(rows, requests)
    assert type(result) is tuple and len(result) == len(rows)
    for row, want, got in zip(rows, expected, result):
        exact(compute(row), want)
        exact(compute(Indexed(row)), want)
        exact(got, want)
    return result, expected


def boundaries():
    tests = (
        ((8, 0, 0, 60, 40, 92, 4, 2, 1, 30, 0, 0), (2, 2, 90, 30)),
        ((8, 1, 0, 60, 40, 92, 4, 2, 1, 30, 0, 0), (1, 2, 90, 30)),
        ((8, 2, 0, 60, 40, 92, 4, 2, 1, 30, 0, 0), (0, 2, 90, 30)),
        ((9, 0, 1, 10, 60, 90, 11, 2, 60, 180, 4, 0), (1, 10, 80, 20)),
        ((9, 0, 1, 10, 60, 67, 10, 2, 60, 180, 4, 0), (0, 7, 60, 0)),
        ((7, 0, 2, 100, 60, 105, 5, 1, 0, 120, 0, 20), (1, 3, 102, 2)),
        ((7, 0, 2, 10, 5, 1, 5, 4, 0, 120, 0, 20), (0, 2, -1, -11)),
        ((7, 2, 2, 10, 5, 1, 5, 5, 0, 120, 0, 20), (3, 0, 0, 0)),
    )
    for row, answer in tests:
        exact(reference(row), answer)
    rows = tuple(row for row, _ in tests) * 16
    verify(rows, ())


def main():
    boundaries()
    saved = []
    previous = None
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == cases(seed)
        for name, job in jobs.items():
            assert type(job) is tuple and len(job) == 2
            rows, requests = job
            assert type(requests) is tuple and not requests
            assert type(rows) is tuple and 128 <= len(rows) <= 768
            assert all(type(r) is tuple and len(r) == 12 for r in rows)
            assert all(type(v) is int and -(1 << 30) <= v < (1 << 30)
                       for row in rows for v in row)
            assert {r[2] for r in rows if r[6] > r[7]} == {0, 1, 2}
            first_priority = {}
            changed = False
            for r in rows:
                assert r[1] in (0, 1, 2) and 0 <= r[7] <= r[6]
                assert r[8] >= 0 and r[9] > 0
                assert (r[10] > 0) == (r[2] == 1)
                assert (r[11] > 0) == (r[2] == 2)
                if first_priority.setdefault(r[0], r[1]) != r[1]:
                    changed = True
            assert changed
            if previous is not None:
                assert rows != previous[name][0]
            saved.append(verify(rows, requests))
            print(seed, name, len(rows), "rows passed")
        previous = jobs
    assert all(result == expected for result, expected in saved)
    print("Boundary checks and saved answers passed.")


if __name__ == "__main__":
    main()
