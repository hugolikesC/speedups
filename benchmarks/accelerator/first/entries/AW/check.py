"""Differential checks against independent evaluation and full ordering."""

from itertools import product
from random import Random

from candidate import run


def reference(score, post, k, payload):
    initial, frames = payload
    fields = dict(initial)
    replies = []
    for changes, items in frames:
        fields.update(changes)
        scores = []
        for x in items:
            raw = score(x, fields.__getitem__) if initial else score(x)
            scores.append(post(raw))
        if k:
            order = sorted(range(len(items)), key=lambda j: (-scores[j], j))
            replies.append(tuple(order[:k]))
        else:
            replies.append(tuple(scores))
    return tuple(replies)


def compare(score, post, payload, counts):
    for k in counts:
        wanted = reference(score, post, k, payload)
        result = run(score, post, k, payload)
        assert type(result) is tuple
        assert all(type(r) is tuple and all(type(v) is int for v in r) for r in result)
        assert result == wanted, (k, payload, result, wanted)
    return len(counts)


def identity(x):
    return x


def bucket(x):
    return -abs(x) // 3


def conditional(item, read):
    if not item:
        return -1
    side = read("selector")
    if (side + item) & 1:
        return read("left") * item + read("left")
    return read("right") * (item + 1)


def plain(*rows):
    return (), tuple(((), row) for row in rows)


def main():
    total = 0
    start = (("selector", 0), ("left", -3), ("right", -3))
    big = 1 << 4100
    assert run(identity, identity, 2, plain((4, 7, 4))) == ((1, 0),)
    total += compare(identity, identity, plain(), (0, 1))
    total += compare(conditional, bucket, (start, ()), (0, 3))
    total += compare(identity, identity, plain((), (5,), (), ()), (0,))
    total += compare(conditional, identity, (start, (
        ((("selector", 1),), ()),
        ((("left", big),), (2,)),
        ((), ()),
        ((), (2,)),
    )), (0,))
    # Empty, uniform, distinct and repeated single frames with every legal k.
    for n in range(7):
        for row in product((-8, 2, -2), repeat=n):
            total += compare(identity, bucket, plain(row), range(n + 1))

    rows = (
        (-9, 2, -2, -9, -9, 2, -2, -9, -9, 2, -2, -9),
        (7, 3, 7, 3, 3, 7, 0, 7, 3),
        (-2, 1, 0, 2, -1, 4, 5, 6, 7, 8, 9, 10),
        (6, -2, 6, 2, 1, -1, 6, 6, 0, 0, 0, 0),
        (-big, big, 0, -big + 1, big - 1, big, -big, 2, 5, big),
        (0,) * 9,
        (-big,),
    )
    for row in rows:
        for post in (identity, bucket):
            total += compare(identity, post, plain(row), range(len(row) + 1))
            total += compare(identity, post, plain(row, row[::-1], row, row),
                             range(len(row) + 1))
    # Changing the selector preserves answers at first but changes future reads.
    row = (0, 1, 2, 0, -3, 4, 1, 2, 4, -3, -2)
    steps = (((), row), ((("selector", 1),), row), ((("right", big),), row),
             ((("right", big),), row), ((("left", -big),), row[::-1]),
             ((("selector", 0), ("left", 5)), row), ((), row))
    total += compare(conditional, identity, (start, steps), range(len(row) + 1))
    total += compare(conditional, identity, (start, steps[-2:-1]), range(len(row) + 1))

    rng = Random(194)
    for case in range(100):
        minimum = rng.randrange(1, 25)
        universe = [rng.randrange(-100, 101) for _ in range(rng.randrange(1, 45))]
        changes = []
        many = 1 if case % 3 == 0 else rng.randrange(2, 10)
        for _ in range(many):
            edits = tuple((name, rng.randrange(-10, 11)) for name, _ in start
                          if rng.randrange(4) == 0)
            items = tuple(rng.choices(universe, k=minimum + rng.randrange(20)))
            changes.append((edits, items))
        counts = (0, 1, rng.randint(1, minimum), minimum)
        total += compare(conditional, bucket, (start, tuple(changes)), counts)
        total += compare(abs, bucket, plain(*(r for _, r in changes)), counts)
    print(total, "differential comparisons and one fixed ranking passed")


if __name__ == "__main__":
    main()
