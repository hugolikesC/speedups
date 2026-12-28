"""Differential checks against evaluation at every original position."""

from random import Random
from sys import hash_info

from candidate import run


def reference(score, post, k, payload):
    initial, frames = payload
    state = dict(initial)
    output = []
    for changes, items in frames:
        for field, replacement in changes:
            state[field] = replacement
        values = []
        for x in items:
            raw = score(x, state.__getitem__) if initial else score(x)
            values.append(post(raw))
        if k:
            order = sorted(range(len(values)), key=lambda i: (-values[i], i))
            output.append(tuple(order[:k]))
        else:
            output.append(tuple(values))
    return tuple(output)


def verify(score, post, payload, ks):
    for k in ks:
        expected = reference(score, post, k, payload)
        actual = run(score, post, k, payload)
        assert type(actual) is tuple and len(actual) == len(expected)
        for j, (reply, want) in enumerate(zip(actual, expected)):
            assert type(reply) is tuple and all(type(i) is int for i in reply)
            assert reply == want, (k, j, len(want))


def same(x):
    return x


def folded(x):
    return -(abs(x) % 17)


def watched(x, read):
    if x % 5 == 0:
        return -x
    if read("switch"):
        return x + read("left") + read("left")
    if x < 0:
        return x * read("right")
    return x - read("left")


START = (("left", 3), ("right", -4), ("switch", 0))


def examples():
    for initial, score in (((), same), (START, watched)):
        verify(score, folded, (initial, ()), (0, 1))
        verify(score, folded, (initial, (((), ()), ((), (3,)), ((), ()))), (0,))
        verify(score, same, (initial, (((), (-7,)), ((), (11,)))), (0, 1))

    example = ((), (((), (4, 7, 4)),))
    assert run(same, same, 2, example) == ((1, 0),)

    huge = 1 << 18000
    collision = hash_info.modulus
    lists = (
        (-huge, huge, 7, -2, huge, 0, -1),
        (huge,) * 256,
        (1, 2, 3) * 80,
        (1, 2, -2) * 80,
        (6, -6) * 120,
        (-1, -2) * 120 + (huge,),
        (1,) * 128 + (huge,) + (1,) * 128,
        (9, 8, 9) * 24 + (10, 10) + (8, 9) * 72,
        tuple(collision * i for i in range(-12, 12)) * 14,
        (3,) * 48 + tuple(range(1050)) * 2 + (3,) * 48,
    )
    for items in lists:
        payload = ((), (((), items), ((), tuple(reversed(items))), ((), items)))
        for post in (same, folded):
            verify(same, post, payload, (0, 1, 3, 7, len(items)))

    deck = (-4, -3, -2, 0, 7, 9) * 50
    frames = (
        ((("right", 11),), deck),
        ((), tuple(reversed(deck))),
        ((("switch", 1),), deck),
        ((("right", -8),), ()),
        ((("left", 7),), tuple(range(15))),
        ((), deck),
        ((("switch", 0),), deck),
        ((), tuple(list(deck))),
        ((), (-4,) * 100),
        ((("right", 23),), (-4,) * 100),
        ((("switch", 1), ("left", -3)), deck),
    )
    verify(watched, same, (START, frames), (0,))
    ranked = tuple(frame for frame in frames if frame[1])
    verify(watched, same, (START, ranked), (0, 1, 3, 8, 15))


def block_edges():
    for k in (2, 3, 5, 8):
        for ratio in (8, 64, 128, 256):
            for offset in (-1, 0, 1):
                n = k * ratio + offset
                items = list(range(-n, 0))
                # An early tie must beat one in the last, higher-maximum block.
                items[:k] = [1] * k
                items[-2:] = [1, 2]
                peak_ties = tuple(int(i % 47 == 0) for i in range(n))
                frames = (((), tuple(items)), ((), peak_ties), ((), tuple(range(n))))
                verify(same, same, ((), frames), (k,))
                verify(same, lambda v: v % 3, ((), frames), (k,))


def random_checks():
    rng = Random(713)
    for trial in range(36):
        k = rng.choice((1, 2, 5, 9, 17))
        initial, score = (START, watched) if trial % 2 else ((), same)
        frames = []
        for _ in range(rng.randint(1, 7)):
            changes = tuple((name, rng.randrange(-2, 3)) for name, _ in initial
                            if rng.randrange(3) == 0)
            size = rng.randint(k, 620)
            span = rng.choice((2, 8, 60, 50000))
            items = tuple(rng.randint(-span, span) for _ in range(size))
            frames.append((changes, items))
        verify(score, rng.choice((same, folded)), (initial, tuple(frames)), (0, k))


if __name__ == "__main__":
    examples()
    block_edges()
    random_checks()
    print("All differential checks passed.")
