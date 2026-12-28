"""Ordered full-sort comparisons for the support queue."""

from random import Random

from workload import cases, special


LIMIT = 10**12


def validate(initial, k, batches):
    assert type(initial) is tuple and 256 <= len(initial) <= 8192
    assert all(type(s) is int and -LIMIT <= s <= LIMIT for s in initial)
    assert type(k) is int and 1 <= k <= len(initial)
    assert type(batches) is tuple and 4 <= len(batches) <= 64
    assert len(initial) * len(batches) <= 240000 and k * len(batches) <= 80000
    assert sum(map(len, batches)) <= 60000
    for batch in batches:
        assert type(batch) is tuple
        ids = set()
        for pair in batch:
            assert type(pair) is tuple and len(pair) == 2
            i, score = pair
            assert type(i) is int and 0 <= i < len(initial) and i not in ids
            assert type(score) is int and -LIMIT <= score <= LIMIT
            ids.add(i)


def exercise(initial, k, batches):
    validate(initial, k, batches)
    reverse = initial[::-1]
    first, second = special(initial, k), special(reverse, k)
    states = [list(initial), list(reverse)]
    saved = []
    for a, b in zip(batches, reversed(batches)):
        for instance, scores, batch in ((first, states[0], a), (second, states[1], b)):
            for i, value in batch:
                scores[i] = value
            # Stable sorting of ascending IDs gives the requested tie order.
            expected = tuple(sorted(range(len(scores)), key=lambda i: -scores[i])[:k])
            answer = instance.apply(batch)
            assert type(answer) is tuple and all(type(i) is int for i in answer)
            assert answer == expected
            saved.append((answer, expected))
    del first, second, instance
    assert all(answer == expected for answer, expected in saved)
    return tuple(answer for answer, _ in saved[::2])


def main():
    one, two = cases(1), cases(2)
    assert type(one) is type(two) is dict and len(one) == len(two) == 1
    assert tuple(one) == tuple(two) and one != two
    label = next(iter(one))
    assert type(label) is str and label.isascii() and 0 < len(label) <= 60
    assert all(c.isalnum() or c in " -" for c in label)
    for seed, job in ((1, one), (2, two)):
        assert cases(seed) == job and type(job[label]) is tuple
        initial, k, polls = job[label]
        replies = exercise(initial, k, polls)
        repeats = sum(a == b for a, b in zip(replies, replies[1:]))
        print(seed, len(polls), sum(map(len, polls)), polls.count(()), repeats)

        draw = Random(seed).random
        choices = (-LIMIT, -2, -1, 0, 0, 1, 2, LIMIT)
        def score():
            return choices[int(draw() * len(choices))]

        baseline = tuple(score() for _ in range(511))
        updates = tuple(tuple((i, score()) for i in range(511) if draw() < rate)
                        for rate in (0.04, 0, 0.8, 0.01, 0.02, 0.1) * 4)
        for count in (1, 9, 60, 500, 511):
            exercise(baseline, count, updates)

    # Deplete the reserve one ticket at a time. Reintroduce an entire
    # tied group, including IDs on opposite sides of the old cutoff.
    baseline = (0,) * 256
    losses = tuple(((i, -LIMIT),) for i in range(12))
    returns = tuple((i, 0) for i in reversed(range(12)))
    exercise(baseline, 5, ((),) + losses + (returns, ((255, LIMIT),), ((255, 0),), ()))
    exercise((-LIMIT,) * 256, 1, ((), ((255, LIMIT),), ((0, LIMIT),), ((0, -LIMIT),)))
    exercise((LIMIT,) * 256, 254, ((), (), (), ()))
    wide = tuple(range(8192))
    exercise(wide, len(wide), (((0, LIMIT),), (), tuple(enumerate(wide[::-1])), ()))
    print("Passed ordered replies, tie boundaries, dense changes and independent instances.")


if __name__ == "__main__":
    main()
