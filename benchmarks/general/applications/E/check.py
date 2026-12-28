"""Check each ordered leaderboard against a stable full sort."""

from random import Random

from workload import cases, special


def exact(actual, expected):
    assert type(actual) is tuple and len(actual) == len(expected)
    assert all(type(i) is int for i in actual)
    assert actual == expected, (actual[:20], expected[:20])


def compare(initial, k, batches):
    # Give two instances the same starting tuple, then different live updates.
    boards = special(initial, k), special(initial, k)
    states = list(initial), list(initial)
    saved = []

    def apply(which, batch):
        scores = states[which]
        for club, value in batch:
            scores[club] = value
        # A stable sort keeps tied IDs in the original increasing order.
        expected = tuple(sorted(range(len(scores)), key=lambda i: -scores[i])[:k])
        reply = boards[which].apply(batch)
        exact(reply, expected)
        saved.append((reply, expected))

    for current, other in zip(batches, reversed(batches)):
        apply(0, current)
        apply(1, other[::-1])
    apply(1, ())
    apply(0, ())
    for actual, expected in saved:
        exact(actual, expected)


def generated(seed):
    job = cases(seed)
    assert type(job) is dict and len(job) == 1 and job == cases(seed)
    name, payload = next(iter(job.items()))
    assert type(name) is str and name.isascii() and 1 <= len(name) <= 60
    assert all(c.isalnum() or c in " -" for c in name)
    assert type(payload) is tuple and len(payload) == 3
    initial, k, batches = payload
    n = len(initial)
    assert type(initial) is tuple and 256 <= n <= 8192
    assert all(type(s) is int and abs(s) <= 10**12 for s in initial)
    assert type(k) is int and 1 <= k <= n
    assert type(batches) is tuple and 4 <= len(batches) <= 64
    assert n * len(batches) <= 240000 and k * len(batches) <= 80000
    assert sum(map(len, batches)) <= 60000 and () in batches and any(batches)
    for batch in batches:
        assert type(batch) is tuple
        assert all(type(p) is tuple and len(p) == 2 for p in batch)
        assert len({i for i, _ in batch}) == len(batch)
        for i, score in batch:
            assert type(i) is int and 0 <= i < n
            assert type(score) is int and abs(score) <= 10**12
    compare(*payload)
    return name, payload


def tied_and_dense():
    cap = 10**12
    tied = (0,) * 256
    changes = (
        (), ((1, -1), (2, -1), (0, -1)),
        ((255, 1), (252, 1), (254, 1), (0, 1)),
        ((254, 0), (255, 0), (252, 0), (0, 0)),
        ((2, 0), (1, 0)), ((1, 0), (5, 0)),
        ((41, cap), (0, cap), (12, -cap)), ((41, -cap), (0, -cap)),
        tuple((i, 5 - i % 11) for i in range(255, -1, -1)),
        tuple((i, 0) for i in range(256)), (),
    )
    for k in (1, 5, 20, 51, 128, 255, 256):
        compare(tied, k, changes)

    n = 8192
    all_ids = tuple(range(n))
    compare(all_ids, n, ((), ((0, cap),), ((n - 1, -cap), (n - 2, cap)), ()))
    compare(all_ids, 7, ((), tuple((i, -i) for i in range(n)),
                         tuple((i, 0) for i in range(12)), ()))


def byte_boundaries():
    # ID 255 holds the largest byte. The first batch creates a tie at the top.
    initial = tuple(range(256))
    changes = (
        ((0, 255), (1, 255), (252, 255)),
        ((255, 256), (0, -1), (1, -1), (252, -1)),
        tuple((i, 256 - i) for i in range(256)),
        tuple((i, 255 - i) for i in range(256)),
        ((0, -1), (1, -1), (2, -1)), (),
    )
    for k in (1, 3, 11, 256):
        compare(initial, k, changes)


def mixed(seed):
    draw = Random(seed).random
    initial = tuple(int(13 * draw()) - 6 for _ in range(311))
    batches = []
    for count in (1, 0, 4, 8, 1, 73, 9, 12, 0, 3, 4, 5, 1, 103, 6):
        pool = list(range(len(initial)))
        batches.append(tuple((pool.pop(int(draw() * len(pool))), int(15 * draw()) - 7)
                             for _ in range(count)))
    for k in (1, 4, 17, 61, 62, 160, 310, 311):
        compare(initial, k, tuple(batches))


def main():
    if not __debug__:
        raise RuntimeError("enable assertions for these checks")
    a, first = generated(1)
    b, second = generated(2)
    assert a == b and first != second
    example = special((96, 99, 97, 97, 93) + (0,) * 251, 3)
    previous = example.apply(())
    exact(example.apply(((4, 98), (1, 97))), (4, 1, 2))
    exact(previous, (1, 2, 3))
    tied_and_dense()
    byte_boundaries()
    mixed(1)
    mixed(2)
    print("OK both generated feeds, ties, dense changes, score limits,",
          "independent instances and retained replies")


if __name__ == "__main__":
    main()
