"""Differential tests against stable full sorting after every request."""

from random import Random

from workload import cases, special


LIMIT = 10**12


def validate(payload):
    initial, k, batches = payload
    n = len(initial)
    assert type(payload) is tuple and type(initial) is tuple and 256 <= n <= 8192
    assert all(type(v) is int and -LIMIT <= v <= LIMIT for v in initial)
    assert type(k) is int and 1 <= k <= n
    assert type(batches) is tuple and 4 <= len(batches) <= 64
    assert n * len(batches) <= 240000 and k * len(batches) <= 80000
    assert sum(map(len, batches)) <= 60000
    for batch in batches:
        assert type(batch) is tuple
        assert len({i for i, _ in batch}) == len(batch)
        for pair in batch:
            i, v = pair
            assert type(pair) is tuple and type(i) is int and 0 <= i < n
            assert type(v) is int and -LIMIT <= v <= LIMIT


def exercise(payload):
    validate(payload)
    initial, k, batches = payload
    first = special(initial, k), list(initial)
    second = special(initial[::-1], k), list(initial[::-1])
    saved = []
    for forward, backward in zip(batches, reversed(batches)):
        for (board, live), batch in ((first, forward), (second, backward)):
            for i, score in batch:
                live[i] = score
            # The stable sort keeps increasing IDs for equal scores.
            expected = tuple(sorted(range(len(live)), key=lambda i: -live[i])[:k])
            got = board.apply(batch)
            assert type(got) is tuple and all(type(i) is int for i in got)
            assert got == expected, (k, batch, got, expected)
            saved.append((got, expected))
    assert all(reply == expected for reply, expected in saved)


def check_generated():
    previous = None
    for seed in (1, 2):
        data = cases(seed)
        assert type(data) is dict and len(data) == 1 and data == cases(seed)
        (name, payload), = data.items()
        assert type(name) is str and name.isascii() and 1 <= len(name) <= 60
        assert all(c.isalnum() or c in " -" for c in name)
        assert () in payload[2]
        if previous is not None:
            assert name in previous and previous[name] != payload
        exercise(payload)
        previous = data


def check_edges():
    # Drop leaders, restore ties, insert late IDs, then replace the entire board.
    changes = (
        (), ((0, -1),), ((1, -1),), ((0, 0), (1, 0)),
        tuple((i, -LIMIT) for i in range(16)),
        tuple((i, LIMIT) for i in range(255, 239, -1)),
        ((2, LIMIT), (240, -LIMIT), (0, LIMIT)),
        tuple((i, 0) for i in reversed(range(256))), ((255, 0),), (),
    )
    for k in (1, 2, 7, 8, 17, 127, 128, 255, 256):
        exercise(((0,) * 256, k, changes))

    # Many recurring ties, with updates just below and above the rebuild rule.
    for seed in (1, 2):
        draw = Random(seed).random
        initial = tuple(int(11 * draw()) - 5 for _ in range(289))
        batches = []
        for turn in range(64):
            start = int(289 * draw())
            batch = tuple(((start + 19 * j) % 289, int(15 * draw()) - 7)
                          for j in range(turn % 20))
            batches.append(batch)
        for k in (1, 9, 37, 144, 145, 289):
            exercise((initial, k, tuple(batches)))

    full = tuple((i, i % 5) for i in range(8192))
    exercise(((LIMIT,) * 8192, 8192, ((), full, ((0, -LIMIT),), ())))


if __name__ == "__main__":
    check_generated()
    check_edges()
    print("PASS both seeds, sparse and dense edits, ties, saved replies and independent boards")
