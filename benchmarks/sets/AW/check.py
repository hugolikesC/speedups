"""Differential checks for the league workload and its top-k specialist."""

from random import Random

from workload import cases, special


BOUND = 10**12


def replay(spec, requests):
    initial, k = spec
    scores = list(initial)
    engine = special(spec)
    saved = []
    for batch in requests:
        for i, value in batch:
            scores[i] = value
        # Stable sorting preserves ascending ID within a tie.
        expected = tuple(sorted(range(len(scores)), key=scores.__getitem__,
                                reverse=True)[:k])
        actual = engine.apply(batch)
        assert type(actual) is tuple and all(type(i) is int for i in actual)
        assert actual == expected, (batch, actual, expected)
        saved.append((actual, expected))
    del engine
    assert all(answer == expected for answer, expected in saved)


def generated(seed):
    sample = cases(seed)
    assert type(sample) is dict and list(sample) == ["league-table"]
    assert sample == cases(seed)
    spec, requests = sample["league-table"]
    initial, k = spec
    assert type(initial) is tuple and 2048 <= len(initial) <= 12288
    assert k == 10 and all(type(v) is int and abs(v) <= BOUND for v in initial)
    ordered = sorted(initial, reverse=True)
    assert ordered[k - 1] == ordered[k]
    assert type(requests) is list and 64 <= len(requests) <= 100
    assert () in requests and 0 < sum(map(len, requests)) <= 160_000
    scores = list(initial)
    seen = set()
    repeated = changed = unchanged = False
    for batch in requests:
        assert type(batch) is tuple and len(batch) in (0, 2, 4, 6, 8)
        assert len({i for i, _ in batch}) == len(batch)
        for pair in batch:
            assert type(pair) is tuple
            i, value = pair
            assert type(i) is int and 0 <= i < len(scores)
            assert type(value) is int and abs(value) <= BOUND
            assert value - scores[i] in (0, 1, 3)
            repeated |= i in seen
            changed |= value != scores[i]
            unchanged |= value == scores[i]
            scores[i] = value
            seen.add(i)
    assert repeated and changed and unchanged
    replay(spec, requests)
    # Force corrections, a crowded cutoff and a full replacement at league size.
    reset = tuple((i, 0) for i in reversed(range(len(initial))))
    replay(spec, [reset, ((0, -1),), ((0, 0), (k, BOUND)), ((k, -BOUND),), ()])
    return initial, list(map(len, requests))


def stress(seed):
    random = Random(seed).random
    values = (-BOUND, -1, 0, 0, 1, BOUND)
    initial = tuple(range(-36, 37))
    requests = []
    for size in (0, 1, 2, 8, 10, 17, 73, 3) * 12:
        available = list(range(len(initial)))
        batch = []
        for _ in range(size):
            i = available.pop(int(random() * len(available)))
            batch.append((i, values[int(random() * len(values))]))
        requests.append(tuple(batch))
    for k in (1, 10, len(initial)):
        replay((initial, k), requests)


def main():
    a, shapes_a = generated(1)
    b, shapes_b = generated(2)
    assert a != b and shapes_a != shapes_b
    for seed in (1, 2):
        stress(seed)

    replay(((-BOUND,), 1), [(), ((0, BOUND),), ((0, -BOUND),)])
    spec = ((0, 5, 5, 5, 0), 2)
    replay(spec, [(), ((4, 5),), ((0, 5),), ((0, 0), (4, 6)),
                  ((4, -BOUND), (1, -BOUND)), ((2, 5),), (),
                  tuple((i, -BOUND) for i in reversed(range(5)))])
    first, second = special(spec), special(spec)
    saved = first.apply(((4, 7),))
    assert second.apply(()) == (1, 2)
    assert second.apply(((0, 9),)) == (0, 1)
    assert first.apply(()) == (4, 1)
    assert first.apply(((4, 0),)) == (1, 2)
    del first, second
    assert saved == (4, 1)
    print("League checks passed.")


if __name__ == "__main__":
    main()
