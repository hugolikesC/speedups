"""Differential tests for the rental reservation board."""

from workload import cases, special


LIMIT = 10**12


def valid_score(value):
    return type(value) is int and -LIMIT <= value <= LIMIT


def validate(job):
    initial, k, batches = job
    assert type(job) is tuple and type(initial) is tuple and type(batches) is tuple
    n = len(initial)
    assert 256 <= n <= 8192 and all(map(valid_score, initial))
    assert type(k) is int and 1 <= k <= n
    assert 4 <= len(batches) <= 64
    assert n * len(batches) <= 240000 and k * len(batches) <= 80000
    assert sum(map(len, batches)) <= 60000
    for batch in batches:
        assert type(batch) is tuple
        ids = set()
        for pair in batch:
            assert type(pair) is tuple
            slot, score = pair
            assert type(slot) is int and 0 <= slot < n and slot not in ids
            assert valid_score(score)
            ids.add(slot)


def replay(jobs):
    # Interleave independent instances and keep every answer after teardown.
    boards = []
    for job in jobs:
        validate(job)
        initial, k, batches = job
        boards.append((special(initial, k), list(initial), k, batches))
    saved = []
    for turn in range(max(len(b) for _, _, _, b in boards)):
        for board, scores, k, batches in boards:
            if turn >= len(batches):
                continue
            changes = batches[turn]
            for slot, score in changes:
                scores[slot] = score
            # Stable ascending sort of negative scores preserves increasing IDs.
            order = sorted(range(len(scores)), key=lambda i: -scores[i])
            expected = tuple(order[:k])
            got = board.apply(changes)
            assert type(got) is tuple and all(type(i) is int for i in got)
            assert got == expected, (turn, k, got, expected)
            saved.append((got, expected))
    return saved


def edges():
    tied = (0,) * 256
    replace = tuple((i, i % 4) for i in reversed(range(256)))
    steps = ((), ((255, 255), (15, 255), (2, 255)), ((2, 0), (15, 0), (255, 0)),
             (), replace, ((255, 254), (0, 254)), ((0, 1), (3, -LIMIT), (9, LIMIT)),
             ((9, -LIMIT), (0, LIMIT)), replace, ())
    jobs = [(tied, k, steps) for k in (1, 3, 128, 129, 256)]
    jobs.append((tied, 12, (((9, 255), (50, 256), (0, 255)), (), replace, ())))
    jobs.append(((LIMIT, -LIMIT) * 128, 1, ((), replace, (), ((255, LIMIT),))))
    jobs.append(((-1,) * 256, 80, (replace, ((0, LIMIT),), (), replace)))
    # A full import on the very first request, then a second board over the
    # same initial tuple that sees none of those writes.
    jobs.append((tied, 3, (replace, (), (), ((200, 4),))))
    jobs.append((tied, 3, ((), (), (), ())))
    large = (255, 0) * 4096
    jobs.append((large, 8192, ((), ((0, -LIMIT),), (), ((8191, LIMIT),))))
    return replay(jobs)


def main():
    jobs = []
    names = []
    for seed in (1, 2):
        data = cases(seed)
        assert type(data) is dict and len(data) == 1 and data == cases(seed)
        (name, job), = data.items()
        assert type(name) is str and name.isascii() and 1 <= len(name) <= 60
        assert all(c.isalnum() or c in " -" for c in name)
        initial, k, batches = job
        assert batches.count(()) == 5
        assert sum(len(batch) == len(initial) for batch in batches) == 4
        print("seed", seed, "requests", len(batches), "writes", sum(map(len, batches)))
        names.append(name)
        jobs.append(job)
    assert names[0] == names[1] and jobs[0][0] != jobs[1][0] and jobs[0][2] != jobs[1][2]
    saved = replay(jobs)
    saved.extend(edges())
    assert all(got == expected for got, expected in saved)
    print(len(saved), "ordered replies and retained copies passed")


if __name__ == "__main__":
    main()
