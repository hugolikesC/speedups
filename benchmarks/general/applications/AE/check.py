"""Compare every reply with a stable full sort of all current scores."""

from random import Random

from workload import cases, special


def validate(job):
    assert type(job) is tuple
    initial, k, batches = job
    n, q = len(initial), len(batches)
    assert type(initial) is type(batches) is tuple
    assert 256 <= n <= 8192 and type(k) is int and 1 <= k <= n
    assert 4 <= q <= 64 and n * q <= 240000 and k * q <= 80000
    assert sum(map(len, batches)) <= 60000
    assert all(type(s) is int and abs(s) <= 10**12 for s in initial)
    for batch in batches:
        assert type(batch) is tuple
        seen = set()
        for pair in batch:
            assert type(pair) is tuple
            i, score = pair
            assert type(i) is int and 0 <= i < n and i not in seen
            assert type(score) is int and abs(score) <= 10**12
            seen.add(i)


def interleave(*jobs):
    states = []
    saved = []
    for job in jobs:
        validate(job)
        initial, k, batches = job
        states.append((special(initial, k), list(initial), k, batches))
    for t in range(max(len(b) for _, _, _, b in states)):
        for runner, scores, k, batches in states:
            if t >= len(batches):
                continue
            batch = batches[t]
            for i, score in batch:
                scores[i] = score
            expected = tuple(sorted(range(len(scores)), key=scores.__getitem__,
                                    reverse=True)[:k])
            answer = runner.apply(batch)
            assert type(answer) is tuple and all(type(i) is int for i in answer)
            assert answer == expected, (t, answer[:10], expected[:10])
            saved.append((answer, expected))
    del states, runner
    assert all(reply == expected for reply, expected in saved)


def stress(seed, n, k):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    initial = tuple(pick(23) - 11 for _ in range(n))
    batches = []
    for size in (0, 1, 7, n // 8, (n+7) // 8, n, 0, 3, 11, 1) * 4:
        ids = list(range(n))
        batches.append(tuple((ids.pop(pick(len(ids))), pick(23) - 11)
                             for _ in range(size)))
    return initial, k, tuple(batches)


def main():
    generated = []
    for seed in (1, 2):
        result = cases(seed)
        assert type(result) is dict and len(result) == 1 and result == cases(seed)
        name, job = next(iter(result.items()))
        assert type(name) is str and name.isascii() and 1 <= len(name) <= 60
        assert all(c.isalnum() or c in " -" for c in name)
        generated.append((name, job))
        print(seed, len(job[0]), job[1], len(job[2]), sum(map(len, job[2])))
        interleave(stress(seed, 257, 1), stress(seed, 431, 39), stress(seed, 349, 349))
    assert generated[0][0] == generated[1][0] and generated[0][1] != generated[1][1]
    interleave(generated[0][1], generated[1][1])

    # Remove most of the leading groups, then lower every score at once.
    limit = 10**12
    drops = (tuple(-i for i in range(256)), 3, (
        (), ((3, -limit), (1, -limit), (0, -limit), (2, -limit)), (),
        tuple((i, -limit) for i in reversed(range(256))),
        ((255, limit), (127, limit), (20, limit), (19, limit)), ()))
    ties = ((0,) * 256, 12, ((), ((0, -1), (255, 1)), ((255, 0), (0, 0)),
                            ((100, 0),), (), ((12, 1), (11, 1))))
    large = ((1,) * 8192, 8192, ((), ((0, -limit), (8191, limit)),
                                tuple((i, i % 5) for i in range(8192)), ()))
    interleave(drops, ties, large)
    print("All full-sort comparisons and retained replies passed.")


if __name__ == "__main__":
    main()
