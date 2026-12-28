"""Validate the ticket board against a stable full sort after each update."""

from random import Random

from workload import cases, special


def validate(job):
    initial, k, batches = job
    n = len(initial)
    assert type(job) is tuple and type(initial) is tuple and 256 <= n <= 8192
    assert all(type(s) is int and abs(s) <= 10**12 for s in initial)
    assert type(k) is int and 1 <= k <= n
    assert type(batches) is tuple and 4 <= len(batches) <= 64
    assert n * len(batches) <= 240000 and k * len(batches) <= 80000
    assert sum(map(len, batches)) <= 60000
    for batch in batches:
        assert type(batch) is tuple and len({p[0] for p in batch}) == len(batch)
        for pair in batch:
            i, s = pair
            assert type(pair) is tuple and type(i) is int and 0 <= i < n
            assert type(s) is int and abs(s) <= 10**12


def replay(job):
    validate(job)
    initial, k, batches = job
    board = special(initial, k)
    scores = list(initial)
    for batch in batches:
        for i, score in batch:
            scores[i] = score
        # Equal scores retain the original ascending ID order.
        expected = tuple(sorted(range(len(scores)), key=lambda i: -scores[i])[:k])
        answer = board.apply(batch)
        assert type(answer) is tuple and all(type(i) is int for i in answer)
        assert answer == expected
        yield answer, expected


def edge_jobs(seed):
    high = 10**12
    tied = (0,) * 256
    edits = ((), ((255, high), (0, -high)), ((255, 0), (0, 0)),
             ((52, 1), (8, 1), (7, 1)), ((7, 0), (8, 0)), ((52, 0),), ())
    for k in (1, 8, 128, 255, 256):
        yield tied, k, edits

    # Empty the reserve, insert many new leaders, then demote and restore them.
    lower = tuple((i, -high) for i in range(14))
    promote = tuple((i, high) for i in range(255, 220, -1))
    demote = tuple((i, -1) for i, _ in promote)
    yield tuple(range(255, -1, -1)), 10, (lower, (), promote, demote, promote, ())

    draw = Random(seed).random
    for n, k in ((256, 3), (513, 45), (1024, 600), (8192, 8192)):
        initial = tuple(int(draw() * 11) - 5 for _ in range(n))
        batches = []
        for count in (1, n // 4 - 1, (n + 3) // 4, n, 0, 7):
            ids = list(range(n))
            batch = []
            for i in range(count):
                j = i + int((n - i) * draw())
                ids[i], ids[j] = ids[j], ids[i]
                score = int(draw() * 11) - 5
                batch.append((ids[i], score))
            batches.append(tuple(batch))
        yield initial, k, tuple(batches)


def main():
    saved = []
    jobs = []
    for seed in (1, 2):
        data = cases(seed)
        assert type(data) is dict and len(data) == 1
        label, = data
        assert type(label) is str and 1 <= len(label) <= 60 and label.isascii()
        assert all(ch.isalnum() or ch in ' -' for ch in label)
        job = data[label]
        validate(job)
        initial, k, batches = job
        assert () in batches and any(batches)
        print(seed, len(initial), k, len(batches), sum(map(len, batches)))
        jobs.append((label, job))
    assert jobs[0][0] == jobs[1][0] and jobs[0][1] != jobs[1][1]

    # Keep both engines alive, advancing them in alternating order.
    for pair in zip(replay(jobs[0][1]), replay(jobs[1][1]), strict=True):
        saved.extend(pair)
    for seed, (label, job) in enumerate(jobs, 1):
        assert cases(seed) == {label: job}
        for extra in edge_jobs(seed):
            saved.extend(replay(extra))
    assert all(answer == expected for answer, expected in saved)
    print('Checked', len(saved), 'ordered replies and their stability.')


if __name__ == '__main__':
    main()
