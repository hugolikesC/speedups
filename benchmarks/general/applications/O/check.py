"""Compare every reply with a stable full ranking, including retained replies."""

from random import Random
from re import fullmatch

from workload import cases, special


LIMIT = 10**12


def valid_score(value):
    return type(value) is int and -LIMIT <= value <= LIMIT


def validate(job):
    assert type(job) is tuple and len(job) == 3
    initial, k, batches = job
    n = len(initial)
    assert type(initial) is tuple and 256 <= n <= 8192
    assert all(map(valid_score, initial))
    assert type(k) is int and 1 <= k <= n
    assert type(batches) is tuple and 4 <= len(batches) <= 64
    assert n * len(batches) <= 240_000 and k * len(batches) <= 80_000
    assert sum(map(len, batches)) <= 60_000
    for updates in batches:
        assert type(updates) is tuple
        seen = set()
        for pair in updates:
            assert type(pair) is tuple and len(pair) == 2
            pos, value = pair
            assert type(pos) is int and 0 <= pos < n and pos not in seen
            assert valid_score(value)
            seen.add(pos)


def verify(job):
    validate(job)
    initial, k, batches = job
    left, right = special(initial, k), special(initial, k)
    assert left is not right
    a, b = list(initial), list(initial)
    saved = []
    for front, back in zip(batches, reversed(batches)):
        # Two different histories from the same immutable starting snapshot.
        for worker, scores, batch in ((left, a, front), (right, b, tuple(reversed(back)))):
            for pos, value in batch:
                scores[pos] = value
            ordered = sorted(range(len(scores)), key=lambda i: -scores[i])
            expected = tuple(ordered[:k])
            actual = worker.apply(batch)
            assert type(actual) is tuple and all(type(i) is int for i in actual)
            assert actual == expected
            saved.append((actual, expected))
    assert all(actual == expected for actual, expected in saved)
    return len(saved)


def extra_jobs():
    # Three leaders fall. An untouched tie at ID 4 beats promoted ID 5.
    yield (10,) * 5 + (9,) + (0,) * 250, 2, (
        (), ((0, -1), (1, -1), (2, -1), (5, 10)), ((1, 11), (0, 10)), (),
    )
    # The best score drops to the boundary with a larger positional ID.
    yield (0,) * 255 + (LIMIT,), 1, (
        ((2, 0),), ((255, 0),), ((0, -LIMIT), (254, 0)), (), ((255, LIMIT),),
    )
    # A wide promotion wave followed by the loss of the entire saved prefix.
    yield (0,) * 256, 3, (
        (), tuple((i, 1) for i in range(255, 127, -1)),
        tuple((i, -1) for i in range(128, 134)), ((200, 2), (150, 1)), (),
    )
    yield (-LIMIT,) * 8192, 8192, (
        (), ((8191, LIMIT),), tuple((i, i % 3) for i in reversed(range(8192))), (),
    )
    for seed in (1, 2):
        rng = Random(seed)
        initial = tuple(rng.randrange(-6, 7) for _ in range(256))
        batches = []
        for size in (2, 0, 31, 1, 255, 0, 256, 9, 100, 3, 0, 63):
            ids = rng.sample(range(256), size)
            batches.append(tuple((i, rng.randrange(-6, 7)) for i in ids))
        for k in (1, 2, 3, 5, 6, 21, 60, 61, 128, 256):
            yield initial, k, tuple(batches)


def main():
    total = 0
    samples = []
    for seed in (1, 2):
        data = cases(seed)
        assert type(data) is dict and len(data) == 1
        (name, job), = data.items()
        assert type(name) is str and fullmatch(r"[a-zA-Z0-9 -]{1,60}", name)
        total += verify(job)
        assert data == cases(seed)
        initial, k, batches = job
        assert len(initial) == 1600 and k == 3 and len(batches) == 5
        assert batches[0] == () and all(batches[1:])
        for region, edits in enumerate(batches[1:]):
            assert all(i // 400 == region and v != initial[i] for i, v in edits)
        samples.append(data)
    assert samples[0].keys() == samples[1].keys() and samples[0] != samples[1]
    total += sum(verify(job) for job in extra_jobs())
    print(f"Verified {total} complete replies against stable sorting.")


if __name__ == "__main__":
    main()
