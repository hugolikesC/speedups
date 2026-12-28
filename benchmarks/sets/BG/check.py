"""Differential and input contract checks. Run with python3 -B check.py."""

from random import Random

from workload import cases, special


def _compare(spec, requests, other):
    initial, k = spec
    left = special(spec)
    right = special(spec)
    scores = list(initial)
    alternate = list(initial)
    saved = []

    def verify(board, values, batch):
        for i, score in batch:
            values[i] = score
        order = sorted(range(len(values)), key=lambda i: (-values[i], i))
        expected = tuple(order[:k])
        actual = board.apply(batch)
        assert type(actual) is tuple and all(type(i) is int for i in actual)
        assert actual == expected
        saved.append((actual, expected))

    for step in range(max(len(requests), len(other))):
        if step < len(requests):
            verify(left, scores, requests[step])
        if step < len(other):
            verify(right, alternate, other[step])
    verify(left, scores, ())
    verify(right, alternate, ())
    del left, right
    assert all(answer == expected for answer, expected in saved)


def _workload(seed):
    sample = cases(seed)
    assert type(sample) is dict and list(sample) == ["event-ratings"]
    assert sample == cases(seed)
    spec, requests = sample["event-ratings"]
    initial, k = spec
    n = len(initial)
    limit = 10**12
    assert type(initial) is tuple and 2048 <= n <= 12288
    assert all(type(s) is int and abs(s) <= limit for s in initial)
    assert type(k) is int and 1 <= k <= min(1024, n)
    assert type(requests) is list and 64 <= len(requests) <= 100
    sizes = tuple(map(len, requests))
    assert 0 in sizes and n in sizes and sum(sizes) <= 160000
    assert any(0 < size <= 4 for size in sizes)
    current = list(initial)
    changed = unchanged = tied = False
    for batch in requests:
        assert type(batch) is tuple
        assert len({i for i, _ in batch}) == len(batch)
        for edit in batch:
            assert type(edit) is tuple and len(edit) == 2
            i, value = edit
            assert type(i) is int and 0 <= i < n
            assert type(value) is int and abs(value) <= limit
            changed |= current[i] != value
            unchanged |= current[i] == value
            current[i] = value
        if not tied:
            order = sorted(current, reverse=True)
            tied = order[k - 1] == order[k]
    assert changed and unchanged and tied

    # Exercise the same spec with out-of-distribution scores and batch order.
    equal = tuple((i, -limit) for i in reversed(range(n)))
    promote = tuple((i, limit) for i in range(n - 1, n - 3 * k - 1, -1))
    demote = tuple((i, -limit) for i in range(n - 2 * k, n))
    _compare(spec, requests, [(), equal, promote, demote, tuple(enumerate(initial))])
    return initial, sizes


def _stress(seed):
    random = Random(seed).random

    def draw(n):
        return int(random() * n)

    limit = 10**12
    levels = (-limit, -3, -1, 0, 0, 0, 1, 3, limit)
    for n, k in ((1, 1), (7, 1), (7, 7), (17, 5), (96, 93), (512, 80)):
        # For (512, 80) the stride sample sees only high values, fewer than k.
        initial = tuple(7 if i % 10 == 0 else -7 for i in range(n))
        batches = [(), tuple((i, 0) for i in range(n))]
        for step in range(120):
            size = n if step % 13 == 0 else draw(min(15, n) + 1)
            start = draw(n)
            batches.append(tuple(((start - j) % n, levels[draw(len(levels))])
                                 for j in range(size)))
        _compare((initial, k), batches, batches[::-1])


def main():
    # Move both ends of a tied prefix in one commit, then empty its reserve.
    spec = ((5, 5, 5, 5, 5, 5, 5, 5), 2)
    edits = [(), ((3, -1), (4, 6), (0, 4)), ((3, 5), (0, 5), (4, 5)),
             tuple((i, -1) for i in range(4)), ((7, 5),), ((0, 5),)]
    _compare(spec, edits, edits[::-1])
    # Overflow the reserve without touching the top two, then demote both.
    spec = ((10, 9, 4, 3, 0, 0, 0, 0), 2)
    edits = [((4, 5), (5, 6), (6, 7), (7, 8)), (), ((1, -1), (0, -1))]
    _compare(spec, edits, edits[::-1])
    data1, sizes1 = _workload(1)
    data2, sizes2 = _workload(2)
    assert data1 != data2 and sizes1 != sizes2
    for seed in (1, 2):
        _stress(seed)
    print("ok")


if __name__ == "__main__":
    main()
