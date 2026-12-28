"""Validate the complete board after every batch by stable full sorting."""

from workload import cases, special


def ordered(scores, k):
    return tuple(sorted(range(len(scores)), key=scores.__getitem__, reverse=True)[:k])


def exact(actual, expected):
    assert type(actual) is tuple and all(type(i) is int for i in actual)
    assert actual == expected, (actual, expected)


def exercise(initial, k, batches):
    # Using opposite batch orders lets an accidental shared store affect
    # one instance immediately. Preserve every reply for a final check.
    boards = (special(initial, k), special(initial, k))
    states = (list(initial), list(initial))
    saved = []
    for forward, backward in zip(batches, reversed(batches)):
        for board, scores, batch in zip(boards, states, (forward, backward)):
            for i, value in batch:
                scores[i] = value
            expected = ordered(scores, k)
            shown = board.apply(batch)
            exact(shown, expected)
            saved.append((shown, expected))
    for board, scores in zip(boards, states):
        exact(board.apply(()), ordered(scores, k))
    for reply, expected in saved:
        exact(reply, expected)
    return tuple(reply for reply, _ in saved[::2])


def generated(seed):
    data = cases(seed)
    assert type(data) is dict and len(data) == 1 and data == cases(seed)
    name, payload = next(iter(data.items()))
    assert type(name) is str and 1 <= len(name) <= 60 and name.isascii()
    assert all(c.isalnum() or c in " -" for c in name)
    assert type(payload) is tuple and len(payload) == 3
    initial, k, batches = payload
    assert type(initial) is tuple and 256 <= len(initial) <= 8192
    n = len(initial)
    assert all(type(v) is int and abs(v) <= 10**12 for v in initial)
    assert type(k) is int and 1 <= k <= n
    assert type(batches) is tuple and 4 <= len(batches) <= 64
    assert n * len(batches) <= 240000 and k * len(batches) <= 80000
    assert () in batches and sum(map(len, batches)) <= 60000
    for batch in batches:
        assert type(batch) is tuple
        ids = set()
        for pair in batch:
            assert type(pair) is tuple and len(pair) == 2
            i, value = pair
            assert type(i) is int and 0 <= i < n and i not in ids
            assert type(value) is int and abs(value) <= 10**12
            ids.add(i)
    replies = exercise(*payload)
    changes = sum(a != b for a, b in zip(replies, replies[1:]))
    print("Seed", seed, "edits", sum(map(len, batches)),
          "empty batches", batches.count(()), "board changes", changes)
    return name, payload


def edges():
    initial = (2, 7, 7, 5) + (0,) * 252
    moves = ((), ((0, 7),), ((1, 1), (3, 9)), ((3, 7), (1, 7)),
             ((0, 2), (3, 5)), ((1, 7), (2, 7)), ())
    assert exercise(initial, 2, moves)[:3] == ((1, 2), (0, 1), (3, 0))

    # Every score byte, complete reorderings, a high tie and a falling maximum.
    dense = (tuple((i, 255 - i) for i in range(256)), ((255, 255),),
             ((0, 0), (255, 0)), (), tuple((i, 0) for i in range(256)))
    for k in (1, 17, 256):
        exercise(tuple(range(256)), k, dense)

    # Change representation below the cutoff, then promote and demote IDs.
    limit = 10**12
    wide = ((), ((256, -limit),), ((0, -1), (1, -2), (2, -3)),
            ((256, limit), (3, limit)), ((3, 0), (256, 0)), ())
    exercise((5,) * 257, 3, wide)
    exercise((-limit, limit, 256) + (-5,) * 254, 8, wide)

    largest = (((8191, 255),), (), ((8191, 0), (8190, 1)), ((8190, 0),))
    for k in (1, 8192):
        exercise((0,) * 8192, k, largest)


if __name__ == "__main__":
    first, a = generated(1)
    second, b = generated(2)
    assert first == second and a != b
    edges()
    print("Ordered results, retained replies and independent instances passed.")
