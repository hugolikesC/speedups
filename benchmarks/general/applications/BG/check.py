"""Check complete ordered answers against a stable full sort after every batch."""

from random import Random

from workload import cases, special


def compare(initial, k, batches):
    left = special(initial, k)
    right = special(initial, k)
    a = list(initial)
    b = list(initial)
    saved = []

    def verify(board, scores, batch):
        for i, value in batch:
            scores[i] = value
        # Starting in ID order makes equal scores break toward the smaller ID.
        order = sorted(range(len(scores)), key=lambda i: -scores[i])
        expected = tuple(order[:k])
        actual = board.apply(batch)
        assert type(actual) is tuple and all(type(i) is int for i in actual)
        assert actual == expected
        saved.append((actual, expected))

    for forward, backward in zip(batches, reversed(batches)):
        verify(left, a, forward)
        verify(right, b, backward)
    verify(left, a, ())
    verify(right, b, ())
    del left, right
    assert all(answer == expected for answer, expected in saved)


def check_case(seed):
    result = cases(seed)
    assert type(result) is dict and len(result) == 1 and result == cases(seed)
    label, = result
    assert type(label) is str and label.isascii() and 0 < len(label) <= 60
    assert all(c.isalnum() or c in ' -' for c in label)
    assert type(result[label]) is tuple
    initial, k, batches = result[label]
    n = len(initial)
    assert type(initial) is tuple and 256 <= n <= 8192
    assert type(k) is int and 1 <= k <= n
    assert type(batches) is tuple and 4 <= len(batches) <= 64
    assert n * len(batches) <= 240000 and k * len(batches) <= 80000
    assert () in batches and sum(map(len, batches)) <= 60000
    assert all(type(v) is int and -1 <= v <= 10**12 for v in initial)

    live = list(initial)
    entered = departed = revised = False
    for batch in batches:
        assert type(batch) is tuple and len({i for i, _ in batch}) == len(batch)
        for pair in batch:
            assert type(pair) is tuple
            i, value = pair
            assert type(i) is int and 0 <= i < n
            assert type(value) is int and -1 <= value <= 10**12
            old = live[i]
            entered |= old < 0 <= value
            departed |= value < 0 <= old
            revised |= old >= 0 and value >= 0 and old != value
            live[i] = value
        assert k <= sum(x >= 0 for x in live) < n
    assert entered and departed and revised
    compare(initial, k, batches)
    assert result == cases(seed)
    return label, initial, batches


def edges():
    n = 257
    low, high = -(10**12), 10**12
    ties = tuple((i, 0) for i in reversed(range(n)))
    negative = tuple((i, low + i % 3) for i in range(n))
    events = ((), ((n - 1, high), (1, high), (0, -1)), ties, (),
              ((1, -1), (0, low), (n - 1, 0)), negative, negative,
              ((n - 1, -1), (0, -1)), ties)
    for k in (1, 7, n):
        compare((-1,) * n, k, events)
    # Cross the boundary between too few and exactly enough active IDs.
    compare((0, 1, 1) + (-1,) * (n - 3), 3,
            ((), ((1, -4),), ((5, 0),), ((0, -2), (1, 0)), ()))


def arbitrary(seed):
    draw = Random(seed).randrange
    n = 641
    scores = (-10**12, -8, -1, 0, 0, 4, 19, 10**12)
    initial = tuple(scores[draw(len(scores))] for _ in range(n))
    batches = []
    for _ in range(24):
        first = draw(n)
        batch = tuple(((first - j) % n, scores[draw(len(scores))])
                      for j in range(draw(n + 1)))
        batches.append(batch)
    for k in (1, 32, n // 2, n):
        compare(initial, k, tuple(batches))


def main():
    first, second = check_case(1), check_case(2)
    assert first[0] == second[0] and first[1] != second[1] and first[2] != second[2]
    edges()
    for seed in (1, 2):
        arbitrary(seed)
    print('ok')


if __name__ == '__main__':
    main()
