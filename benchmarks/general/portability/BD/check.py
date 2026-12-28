"""Independent checks for the transfer journal."""

from workload import cases, project, special


def verify(rows, requests):
    assert type(rows) is tuple and 256 <= len(rows) <= 2048
    assert type(requests) is tuple and 12 <= len(requests) <= 96
    assert len(rows) * len(requests) <= 120_000 and len(set(requests)) > 1
    assert all(type(w) is int for w in requests)

    tickets = []
    for row in rows:
        assert type(row) is tuple and len(row) == 7
        assert all(type(x) is int and -(2**30) <= x < 2**30 for x in row)
        _, src, serial, dst, cartons, priority, mode = row
        assert 1 <= src <= 99 and 1 <= dst <= 99 and src != dst
        assert 0 <= serial < 100_000 and cartons > 0
        assert priority in (0, 1, 2) and mode in (0, 1, 2)
        # Read the printed decimal fields independently of the index.
        number = int(f"{src:02d}{serial:05d}")
        key = project(row)
        assert type(key) is int and key == number
        tickets.append(number)

    assert len(set(tickets)) < len(rows)
    expected = []
    for wanted in requests:
        for i, number in enumerate(tickets):
            if wanted == number:
                expected.append(i)
                break
        else:
            expected.append(-1)
    assert -1 in expected and max(expected) >= 0
    actual = special(rows, requests)
    assert type(actual) is tuple and all(type(i) is int for i in actual)
    assert actual == tuple(expected)
    assert special(rows, requests[::-1]) == actual[::-1]
    assert actual == tuple(expected)
    return actual


def edges():
    # The same serial can occur at different sites and in several revisions.
    head = ((256, 99, 99999, 1, 7, 2, 1),
            (255, 1, 0, 2, 8, 0, 0),
            (254, 2, 0, 1, 6, 1, 2),
            (253, 99, 99999, 1, 7, 0, 2),
            (252, 1, 0, 2, 8, 1, 0))
    rest = tuple((i, 3, i, 4, 2, 1, 1) for i in range(251, 0, -1))
    queries = (9_999_999, 100_000, 200_000, 300_001, -1, 10_000_000,
               0, 299_999, 300_251, 9_999_999, 100_000, 99_999)
    assert verify(head + rest, queries) == (0, 1, 2, 255, -1, -1, -1, -1, 5, 0, 1, -1)


def check_history(rows):
    previous = {}
    reprioritized = rerouted = False
    for event, row in enumerate(reversed(rows), 1):
        assert row[0] == event
        identity = row[1:3]
        if identity in previous:
            old = previous[identity]
            assert row[3:5] == old[3:5] and row[5:] != old[5:]
            reprioritized |= row[5] != old[5]
            rerouted |= row[6] != old[6]
        previous[identity] = row
    assert reprioritized and rerouted


def main():
    edges()
    prior = {}
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == cases(seed)
        for name, job in jobs.items():
            assert type(job) is tuple and len(job) == 2 and job != prior.get(name)
            rows, requests = job
            check_history(rows)
            replies = verify(rows, requests)
            print(seed, name, len(rows), "rows", len(requests), "requests",
                  replies.count(-1), "missing")
        prior = jobs
    print("All transfer journal checks passed.")


if __name__ == "__main__":
    main()
