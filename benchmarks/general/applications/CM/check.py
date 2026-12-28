"""Compare interleaved inventory queues with stable full sorting."""

from workload import cases, special


def validate(job):
    assert type(job) is tuple
    initial, k, batches = job
    assert type(initial) is type(batches) is tuple
    n = len(initial)
    assert 256 <= n <= 8192 and type(k) is int and 1 <= k <= n
    assert all(type(x) is int and -10**12 <= x <= 10**12 for x in initial)
    assert 4 <= len(batches) <= 64
    assert n * len(batches) <= 240000 and k * len(batches) <= 80000
    assert sum(map(len, batches)) <= 60000
    for batch in batches:
        assert type(batch) is tuple
        seen = set()
        for update in batch:
            assert type(update) is tuple
            item, score = update
            assert type(item) is int and 0 <= item < n and item not in seen
            assert type(score) is int and -10**12 <= score <= 10**12
            seen.add(item)


def exercise(*jobs):
    queues = []
    for job in jobs:
        validate(job)
        initial, k, batches = job
        queues.append((special(initial, k), list(initial), k, batches))
    saved = []
    for t in range(max(len(job[2]) for job in jobs)):
        for queue, scores, k, batches in queues:
            if t >= len(batches):
                continue
            batch = batches[t]
            for item, value in batch:
                scores[item] = value
            # Stable sorting keeps ascending source IDs inside a tie.
            expected = tuple(sorted(range(len(scores)), key=scores.__getitem__,
                                    reverse=True)[:k])
            got = queue.apply(batch)
            assert type(got) is tuple and all(type(i) is int for i in got)
            assert got == expected
            saved.append((got, expected))
    del queues, queue
    assert all(reply == expected for reply, expected in saved)


def main():
    generated = []
    for seed in (1, 2):
        data = cases(seed)
        assert type(data) is dict and len(data) == 1 and data == cases(seed)
        label, = data
        assert type(label) is str and 1 <= len(label) <= 60 and label.isascii()
        assert all(c.isalnum() or c in ' -' for c in label)
        if generated:
            assert label == previous and data[label] != generated[0]
        previous = label
        job = data[label]
        assert () in job[2]
        generated.append(job)
        print('seed', seed, 'items', len(job[0]), 'k', job[1],
              'batches', len(job[2]), 'pairs', sum(map(len, job[2])))
    exercise(*generated)

    bound = 10**12
    equal = (0,) * 256
    changes = ((), ((255, bound), (0, -bound)), ((1, bound), (2, bound)),
               ((2, 0), (1, 0), (255, 0)), (), ((0, 0),), ((17, 0),))
    exercise((equal, 1, changes), (equal, 256, changes),
             (equal, 7, tuple(batch[::-1] for batch in changes)))

    # Updates below the cutoff must survive until a later demotion.
    initial = (9, 7, 5) + (-2,) * 253
    edits = ((), ((20, 4), (21, 3)), ((22, 4),), ((1, -4), (2, -3)),
             ((4, 4),), ((0, -2), (22, 10)), (), ((22, 10),))
    many = tuple(range(8192))
    dense = tuple((i, -bound if i % 5 else bound) for i in reversed(many))
    exercise((initial, 3, edits), (many, 8192, ((), dense, (), ((7, 0),))))
    print('Exact types, ordering, independent instances and saved replies passed.')


if __name__ == '__main__':
    main()
