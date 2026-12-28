"""Compare every poll with independent stable full sorting."""

from random import Random

from workload import cases, special


LIMIT = 10**12


def validate(job):
    assert type(job) is tuple and len(job) == 3
    initial, k, batches = job
    n = len(initial)
    assert type(initial) is tuple and 256 <= n <= 8192
    assert all(type(s) is int and -LIMIT <= s <= LIMIT for s in initial)
    assert type(k) is int and 1 <= k <= n
    assert type(batches) is tuple and 4 <= len(batches) <= 64
    assert n * len(batches) <= 240000 and k * len(batches) <= 80000
    assert sum(map(len, batches)) <= 60000
    for batch in batches:
        assert type(batch) is tuple
        seen = set()
        for pair in batch:
            assert type(pair) is tuple and len(pair) == 2
            i, score = pair
            assert type(i) is int and 0 <= i < n and i not in seen
            assert type(score) is int and -LIMIT <= score <= LIMIT
            seen.add(i)


def full_sort(scores, k):
    # Starting from increasing IDs makes ties stable without packing a key.
    return tuple(sorted(range(len(scores)), key=lambda i: -scores[i])[:k])


def compare(initial, k, batches):
    validate((initial, k, batches))
    engines = (special(initial, k), special(initial, k))
    states = (list(initial), list(initial))
    saved = []
    previous = full_sort(initial, k)
    changes = refreshes = 0
    # Replay in opposite orders to expose accidental state sharing.
    for pair in zip(batches, reversed(batches)):
        for side, batch in enumerate(pair):
            scores = states[side]
            for i, replacement in batch:
                if side == 0 and scores[i] != replacement:
                    changes += 1
                scores[i] = replacement
            expected = full_sort(scores, k)
            answer = engines[side].apply(batch)
            assert type(answer) is tuple and len(answer) == k
            assert all(type(i) is int for i in answer)
            assert answer == expected
            saved.append((answer, expected))
            if side == 0:
                refreshes += expected != previous
                previous = expected
    del engines
    assert all(reply == want for reply, want in reversed(saved))
    return changes, refreshes


def edges():
    # First store unseen changes below the cutoff, then expose them.
    low = ((240, 4), (90, 3))
    compare((5,) * 8 + (1,) * 248, 8, (
        low, (), low, tuple((i, 0) for i in range(6)),
        ((1, 4), (240, 4), (0, 4)), ((0, 0), (1, 0)),
        ((90, LIMIT), (91, LIMIT), (240, -LIMIT)), (),
    ))
    # Boundary ties, full replacements, a change of representation late
    # in a batch and subsequent out-of-range scores.
    n = 256
    batches = (
        (), ((0, 0), (255, 5)), ((0, 5),), ((0, 5),), (),
        tuple((i, i % 6) for i in range(n - 1, -1, -1)),
        ((0, 4), (1, 3), (255, -LIMIT)), ((254, LIMIT), (2, LIMIT)),
        tuple((i, -LIMIT) for i in range(n)), (),
    )
    for k in (1, 12, 64, 65, n):
        compare((5,) * n, k, batches)
    compare((0,) * 8192, 1, (((8191, 1),), (), ((0, 1),), ((8191, 0),)))


def randomized(seed):
    rng = Random(seed)
    for wide in (False, True):
        def score():
            return int(rng.random() * (2 * LIMIT + 1)) - LIMIT if wide else int(rng.random() * 6)

        n = 387
        initial = tuple(score() for _ in range(n))
        batches = []
        for _ in range(12):
            start = int(rng.random() * n)
            size = int(rng.random() * (n + 1))
            batch = tuple(((start + j) % n, score()) for j in range(size))
            batches.extend((batch, (), batch))
        compare(initial, 39, tuple(batches))


def main():
    first = cases(1)
    for seed in (1, 2):
        data = cases(seed)
        assert type(data) is dict and len(data) == 1
        label, job = next(iter(data.items()))
        assert type(label) is str and label.isascii() and 1 <= len(label) <= 60
        assert all(c.isalnum() or c in " -" for c in label)
        assert label in first and (seed == 1 or first[label] != job)
        initial, k, batches = job
        assert () in batches and any(a and a == b for a, b in zip(batches, batches[1:]))
        changes, refreshes = compare(*job)
        assert 0 < changes < sum(map(len, batches))
        assert 0 < refreshes < len(batches)
        assert data == cases(seed)
        print("Seed", seed, "items", len(initial), "k", k,
              "changed ratings", changes, "changed answers", refreshes)
        randomized(seed)
    edges()
    print("Full-sort, interleaving and saved-reply checks passed.")


if __name__ == "__main__":
    main()
