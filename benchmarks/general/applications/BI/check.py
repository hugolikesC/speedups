"""Compare the online shortlist with a stable full sort after each feed."""

from workload import cases, special


def validate(job):
    assert type(job) is tuple
    initial, k, batches = job
    n = len(initial)
    assert type(initial) is tuple and 256 <= n <= 8192
    assert type(k) is int and 1 <= k <= n
    assert type(batches) is tuple and 4 <= len(batches) <= 64
    assert n * len(batches) <= 240000 and k * len(batches) <= 80000
    assert sum(map(len, batches)) <= 60000
    assert all(type(s) is int and abs(s) <= 10**12 for s in initial)
    for batch in batches:
        assert type(batch) is tuple
        assert all(type(pair) is tuple and len(pair) == 2 for pair in batch)
        assert len({i for i, _ in batch}) == len(batch)
        for i, score in batch:
            assert type(i) is int and 0 <= i < n
            assert type(score) is int and abs(score) <= 10**12


def replay(job, saved):
    validate(job)
    initial, k, batches = job
    scores = list(initial)
    instance = special(initial, k)
    for batch in batches:
        for i, score in batch:
            scores[i] = score
        ranked = sorted(range(len(scores)), key=scores.__getitem__, reverse=True)
        expected = tuple(ranked[:k])
        got = instance.apply(batch)
        assert type(got) is tuple and all(type(i) is int for i in got)
        assert got == expected, (k, batch, expected, got)
        saved.append((got, expected))
        yield


def interleave(first, second, saved):
    a, b = replay(first, saved), replay(second, saved)
    for _ in range(max(len(first[2]), len(second[2]))):
        next(a, None)
        next(b, None)


def edges(saved):
    # A title drops and regains a score while older heap entries still exist.
    scores = (9, 8, 7, 6) + (0,) * 252
    changes = ((), ((9, 6), (8, 6)), ((9, 0), (8, 1)), ((9, 6), (8, 6)),
               ((0, -1), (1, -1), (2, -1), (3, -1)), (),
               ((8, 10**12), (9, -10**12)), ((9, 10**12), (8, 10**12)))
    interleave((scores, 3, changes), (scores, 1, changes), saved)

    # Replace the entire catalogue repeatedly, reverse batch order, and
    # cross a large tied boundary with one leader and with every ID retained.
    dense = tuple(tuple((i, ((i * 17 + t) % 13) - 6)
                        for i in range(255, -1, -1)) for t in range(17))
    dense += (tuple((i, 0) for i in range(256)), ())
    interleave(((0,) * 256, 1, dense), ((0,) * 256, 256, dense), saved)

    n = 8192
    batches = ((), ((8191, 1), (4095, -1)), ((0, -2), (8191, 0)), ())
    interleave(((0,) * n, n - 1, batches), ((0,) * n, n // 2, batches), saved)


def main():
    saved = []
    a, b = cases(1), cases(2)
    assert type(a) is type(b) is dict and len(a) == len(b) == 1
    assert tuple(a) == tuple(b) and a != b and a == cases(1) and b == cases(2)
    label = next(iter(a))
    assert type(label) is str and 1 <= len(label) <= 60
    assert label.isascii() and all(c.isalnum() or c in " -" for c in label)
    for seed, job in ((1, a[label]), (2, b[label])):
        assert () in job[2]
        print(seed, len(job[0]), "titles", len(job[2]), "feeds",
              sum(map(len, job[2])), "replacements")
    interleave(a[label], b[label], saved)
    edges(saved)
    assert a == cases(1) and b == cases(2)
    assert all(reply == expected for reply, expected in saved)
    print(len(saved), "full-sort comparisons and retained replies passed.")


if __name__ == "__main__":
    main()
