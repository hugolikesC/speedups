"""Compare every response against a fresh stable sort, including ties."""

from random import Random

from workload import cases, special


def validate(job):
    assert type(job) is tuple and len(job) == 3
    initial, k, batches = job
    n = len(initial)
    assert type(initial) is tuple and 256 <= n <= 8192
    assert all(type(s) is int and abs(s) <= 10**12 for s in initial)
    assert type(k) is int and 1 <= k <= n
    assert type(batches) is tuple and 4 <= len(batches) <= 64
    assert sum(map(len, batches)) <= 60000
    assert n * len(batches) <= 240000 and k * len(batches) <= 80000
    for batch in batches:
        assert type(batch) is tuple
        seen = set()
        for item in batch:
            assert type(item) is tuple and len(item) == 2
            i, s = item
            assert type(i) is int and 0 <= i < n and i not in seen
            assert type(s) is int and abs(s) <= 10**12
            seen.add(i)


def exercise(job):
    validate(job)
    initial, k, batches = job
    boards = (special(initial, k), special(initial, k))
    current = (list(initial), list(initial))
    saved = []
    previous = None
    changed = 0
    for forward, backward in zip(batches, reversed(batches)):
        for side, update in enumerate((forward, tuple(reversed(backward)))):
            scores = current[side]
            for panel, replacement in update:
                scores[panel] = replacement
            order = sorted(range(len(scores)), key=scores.__getitem__, reverse=True)
            expected = tuple(order[:k])
            result = boards[side].apply(update)
            assert type(result) is tuple and all(type(i) is int for i in result)
            assert result == expected, (side, update, result, expected)
            saved.append((result, expected))
            if side == 0:
                changed += previous is not None and result != previous
                previous = result
    return changed, saved


def edges():
    limit = 10**12
    tied = (0,) * 256
    boundary = ((), ((4, -1), (5, 0)), ((4, 0),), ((3, limit), (4, limit)),
                ((0, limit), (3, -limit), (255, 1)), (), ((255, 1),),
                tuple((i, 0) for i in range(255, -1, -1)), ())
    for k in (1, 5, len(tied)):
        yield tied, k, boundary

    # Nonempty first batch and changes to previously hidden scores.
    yield tuple(range(257)), 4, (
        ((256, 1), (255, -1)), ((0, 248), (2, 249)), (),
        ((254, -2), (253, -3), (252, -4), (251, -5)),
        ((1, -limit), (256, limit)), (), ())

    n = 8192
    yield (limit,)*n, n, (
        (), tuple((i, i % 7 - 3) for i in reversed(range(n))),
        ((0, limit), (n-1, -limit)), ())

    for seed in (1, 2):
        draw = Random(seed).random
        n = 512
        initial = tuple(int(draw()*10) for _ in range(n))
        batches = []
        for size in (0, 1, 31, 32, 33, 500, 5, 0, 3, 15, 250, 7):
            first = int(draw()*n)
            batches.append(tuple(((first + j*37) % n, int(draw()*25) - 10)
                                 for j in range(size)))
        yield initial, 45, tuple(batches)


def main():
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    retained = []
    first = cases(1)
    for seed in (1, 2):
        data = cases(seed)
        assert type(data) is dict and len(data) == 1 and data == cases(seed)
        (name, job), = data.items()
        assert type(name) is str and name.isascii() and 1 <= len(name) <= 60
        assert all(c.isalnum() or c in " -" for c in name)
        assert name in first
        if seed == 2:
            assert job[0] != first[name][0] and job[2] != first[name][2]
        changed, history = exercise(job)
        retained.extend(history)
        polls = job[2]
        print(seed, len(polls), "polls,", polls.count(()), "empty,",
              sum(map(len, polls)), "updates,", changed, "ranking changes")
    for job in edges():
        retained.extend(exercise(job)[1])
    assert all(old == expected for old, expected in retained)
    print("Ordered responses verified", len(retained))


if __name__ == "__main__":
    main()
