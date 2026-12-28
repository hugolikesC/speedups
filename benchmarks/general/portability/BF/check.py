"""Check the offer feed and compare every answer with a first-match scan."""

from workload import cases, project, special


def decode(wanted):
    stop, flags = divmod(wanted, 4)
    mode, priority = divmod(flags, 2)
    return stop, mode, priority


def scan(rows, requests):
    answers = []
    for wanted in requests:
        fields = decode(wanted)
        for i, row in enumerate(rows):
            if row[:3] == fields:
                answers.append(i)
                break
        else:
            answers.append(-1)
    return tuple(answers)


def verify(rows, requests):
    for row in rows:
        key = project(row)
        assert type(key) is int and decode(key) == row[:3]
    actual = special(rows, requests)
    assert type(actual) is tuple and all(type(i) is int for i in actual)
    assert actual == scan(rows, requests)
    return actual


def check_feed(rows, requests):
    assert type(rows) is tuple and 256 <= len(rows) <= 2048
    assert type(requests) is tuple and 12 <= len(requests) <= 96
    assert len(rows) * len(requests) <= 120000 and len(set(requests)) > 1
    assert all(type(w) is int and -(2**30) <= w < 2**30 for w in requests)
    assert {decode(w)[1:] for w in requests} == {(0, 0), (0, 1), (1, 0), (1, 1)}
    buckets = {}
    for row in rows:
        assert type(row) is tuple and len(row) == 6
        assert all(type(v) is int and -(2**30) <= v < 2**30 for v in row)
        stop, mode, priority, line, minutes, cents = row
        assert stop > 0 and mode in (0, 1) and priority in (0, 1)
        assert min(line, minutes, cents) > 0
        buckets.setdefault(row[:3], []).append((line, minutes, cents))
    for (stop, mode, priority), offers in buckets.items():
        assert len(offers) == 2
        first, other = offers
        if priority == 0:
            assert first[::-1] <= other[::-1]
            assert sorted(offers) == sorted(buckets[stop, mode, 1])
        else:
            assert first[1:] + first[:1] <= other[1:] + other[:1]
    assert any(offers[0] != buckets[s, m, 1][0]
               for (s, m, p), offers in buckets.items() if p == 0)
    result = verify(rows, requests)
    assert -1 in result and any(i >= 0 for i in result)
    return result


def edges():
    # Offers for one key can be interleaved with other stops and modes.
    rows = ((7, 0, 0, 11, 25, 200), (8, 1, 1, 3, 6, 90),
            (7, 1, 0, 11, 25, 120), (7, 0, 0, 12, 15, 250),
            (7, 0, 1, 12, 15, 250), (7, 0, 0, 11, 25, 200))
    req = (28, 29, 30, 31, 35, 28, -1, 0, 2**30 - 1)
    assert verify(rows, req) == (0, 4, 2, -1, 1, 0, -1, -1, -1)
    assert verify(rows, ()) == ()
    assert verify((), req) == (-1,) * len(req)
    assert verify((rows[3], rows[0]), (28, 28, 29)) == (0, 0, -1)


def main():
    edges()
    saved = []
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == cases(seed)
        for name, job in jobs.items():
            assert type(job) is tuple and len(job) == 2
            result = check_feed(*job)
            if name == "adverse":
                assert all(i == -1 for i in result[::2])
                assert all(i >= 0 for i in result[1::2])
            saved.append((job, result))
        if seed == 1:
            first = jobs
        else:
            for name in jobs:
                assert jobs[name][0] != first[name][0]
                assert jobs[name][1] != first[name][1]
    for job, result in reversed(saved):
        assert scan(*job) == result == special(*job)
    print("Fare feed, first matches, saved answers and edge cases passed.")


if __name__ == "__main__":
    main()
