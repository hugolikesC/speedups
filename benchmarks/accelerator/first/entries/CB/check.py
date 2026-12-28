"""Differential checks against direct scoring and a complete position sort."""

from itertools import product
from random import Random

import candidate


def reference(score, post, k, payload):
    initial, frames = payload
    fields = dict(initial)
    replies = []
    for changes, items in frames:
        fields.update(changes)
        if initial:
            values = tuple(post(score(x, lambda name: fields[name])) for x in items)
        else:
            values = tuple(post(score(x)) for x in items)
        if k:
            order = sorted(range(len(items)), key=lambda i: (-values[i], i))
            replies.append(tuple(order[:k]))
        else:
            replies.append(values)
    return tuple(replies)


def check(score, post, k, payload, hand=None):
    expected = reference(score, post, k, payload)
    if hand is not None:
        assert expected == hand
    actual = candidate.run(score, post, k, payload)
    assert type(actual) is tuple
    assert all(type(row) is tuple and all(type(x) is int for x in row) for row in actual)
    assert actual == expected, (k, payload, actual, expected)


def identity(x):
    return x


def lookup(x, read):
    return read("abc"[x])


def branch(x, read):
    if not x:
        return 23
    name = "a" if read("switch") == 0 else "b"
    return 2 * read(name) - read(name) + x - 1


def examples():
    check(identity, identity, 2, ((), (((), (4, 7, 4)),)), ((1, 0),))
    for k in (0, 1):
        check(identity, identity, k, ((), ()))
        check(identity, identity, k, ((), (((), (-5,)),)))
        check(lookup, identity, k, ((("a", -6),), (((), (0,)),)))
    check(identity, identity, 0, ((), (((), ()),)), ((),))
    check(lookup, identity, 0, ((("a", 8),), ()), ())
    big = 1 << 212
    for items in ((big,) * 5, (-big, big), (-1, -2, 0, 2, 1, -big, big, -2)):
        for k in (0, 1, 2, len(items)):
            check(abs, lambda x: -x, k, ((), (((), items),)))
    tied = (-8, 9, -7, -8, 9, -1, 9, 9, 9, -1, -7, 9)
    check(identity, identity, 3, ((), (((), tied),)), ((1, 4, 6),))

    initial = (("a", 21), ("b", 29), ("switch", 0))
    items = (1, 0, 1)
    frames = (
        ((), items),
        ((("switch", 1),), items),     # Same display, different reads.
        ((("b", -3),), items),
        ((("a", 100),), (0, 1)),
        ((), items),                   # All keys resident, new order.
        ((("b", 47),), items),
        ((("a", 50), ("switch", 0)), items),
    )
    check(branch, lambda x: x // 10, 0, (initial, frames),
          ((2, 2, 2), (2, 2, 2), (-1, 2, -1), (2, -1), (-1, 2, -1),
           (4, 2, 4), (5, 2, 5)))
    for k in (1, 2):
        check(branch, lambda x: x // 10, k, (initial, frames))
    check(branch, identity, 0, (initial, (((), items), ((("a", -big),), ()),
                                        ((), (0,)), ((), items))))


def cutoff_cases():
    # Every transition between three ternary scores, with duplicate positions
    # on either side of possible tie boundaries.
    rows = [tuple(zip("abc", values)) for values in product((-1, 0, 1), repeat=3)]
    items = (0, 1, 2, 1, 0)
    for before in rows:
        for after in rows:
            payload = before, (((), items), (after, items))
            for k in (1, 2, 4):
                check(lookup, identity, k, payload)


def plain(x):
    return x // 2 if x % 3 else -7


def watched(x, read):
    if x % 5 == 0:
        return plain(x)
    name = "abc"[(x + read("gate")) % 3]
    bias = read(name)
    if bias & 1:
        bias -= read("extra")
    return plain(x) + read(name) + bias


def random_cases(seed):
    rng = Random(seed)
    pool = (-(1 << 140), -5, -2, -1, 0, 1, 2, 3, 9, 1 << 178)
    names = ("a", "b", "c", "gate", "extra")
    initial = tuple((name, rng.choice(pool)) for name in names)
    for score, fields in ((plain, ()), (watched, initial)):
        for length in (1, 1, 2, 3, 8, 12, 17, 22):
            frames = []
            for i in range(length):
                if not i or i % 5 == 4:
                    items = tuple(rng.choice(pool) if rng.randrange(3) else rng.randint(-99, 99)
                                  for _ in range(rng.randint(4, 40)))
                elif i % 5 == 3:
                    items = items[::-1]
                else:
                    items = tuple(list(items))
                changes = ()
                if fields and i % 5 != 3:
                    touched = rng.sample(names, rng.choice((0, 1, 1, 2, len(names))))
                    changes = tuple((name, rng.choice(pool)) for name in touched)
                frames.append((changes, items))
            for k in (0, 1, 2, 4):
                check(score, lambda x: x // 4, k, (fields, tuple(frames)))


if __name__ == "__main__":
    examples()
    cutoff_cases()
    random_cases(1)
    random_cases(2)
