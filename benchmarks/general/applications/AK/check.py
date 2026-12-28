"""Compare each board poll with a fresh stable sort."""

from workload import cases, special


LIMIT = 10**12


def validate(initial, k, batches):
    assert type(initial) is tuple and 256 <= len(initial) <= 8192
    assert all(type(v) is int and -LIMIT <= v <= LIMIT for v in initial)
    assert type(k) is int and 1 <= k <= len(initial)
    assert type(batches) is tuple and 4 <= len(batches) <= 64
    assert len(initial) * len(batches) <= 240000 and k * len(batches) <= 80000
    assert sum(map(len, batches)) <= 60000
    for batch in batches:
        assert type(batch) is tuple
        seen = set()
        for pair in batch:
            assert type(pair) is tuple and len(pair) == 2
            trip, delay = pair
            assert type(trip) is int and 0 <= trip < len(initial) and trip not in seen
            assert type(delay) is int and -LIMIT <= delay <= LIMIT
            seen.add(trip)


def reference(scores, k, batch):
    for trip, delay in batch:
        scores[trip] = delay
    # Stable sorting preserves increasing ID among equal scores.
    return tuple(sorted(range(len(scores)), key=scores.__getitem__, reverse=True)[:k])


def check(initial, k, batches):
    validate(initial, k, batches)
    other_initial = tuple(-v for v in initial[::-1])
    other_k = max(1, k // 2)
    board = special(initial, k)
    other = special(other_initial, other_k)
    scores = list(initial)
    opposite = list(other_initial)
    saved = []
    previous = None
    repeats = 0
    for batch in batches:
        expected = reference(scores, k, batch)
        result = board.apply(batch)
        assert type(result) is tuple and result == expected
        assert all(type(trip) is int for trip in result)
        repeats += expected == previous
        previous = expected
        saved.append((result, expected))

        mirrored = tuple((len(initial) - 1 - i, -v) for i, v in reversed(batch))
        expected = reference(opposite, other_k, mirrored)
        result = other.apply(mirrored)
        assert type(result) is tuple and result == expected
        assert all(type(trip) is int for trip in result)
        saved.append((result, expected))
    del board, other
    for result, expected in saved:
        assert result == expected
    return repeats


def edges():
    # All tied, first poll nonempty, and changes on either side of the cutoff.
    flat = (0,) * 256
    yield flat, 3, (((0, -1),), ((0, 0), (255, 0)), ((1, 0),), (),
                    ((0, -1), (1, -1), (2, -1)), ((255, LIMIT), (0, 0)))
    # A change below the displayed scores becomes relevant several polls later.
    yield (50, 40, 30) + (0,) * 253, 3, ((), ((201, 29),), (), ((0, -1),),
                                          ((1, 29), (2, 29)), ())
    yield flat, 1, ((), ((255, LIMIT),), ((1, LIMIT),), ((1, -LIMIT),),
                    ((255, -LIMIT),), ())
    # Many distinct scores, complete replacement, one enormous tie, then a split.
    n = 8192
    yield tuple(range(n)), n, ((), tuple((i, -LIMIT) for i in range(n - 1, -1, -1)),
                               tuple((i, LIMIT - i) for i in range(n)), ())


def main():
    jobs = []
    for seed in (1, 2):
        job = cases(seed)
        assert type(job) is dict and len(job) == 1 and job == cases(seed)
        name, = job
        assert type(name) is str and name.isascii() and 1 <= len(name) <= 60
        assert all(c.isalnum() or c in " -" for c in name)
        payload = job[name]
        assert type(payload) is tuple and len(payload) == 3
        repeats = check(*payload)
        assert job == cases(seed)
        jobs.append((name, payload))
        print(seed, "unchanged replies", repeats, "of", len(payload[2]) - 1)
    assert jobs[0][0] == jobs[1][0] and jobs[0][1] != jobs[1][1]
    for payload in edges():
        check(*payload)
    print("OK")


if __name__ == "__main__":
    main()
