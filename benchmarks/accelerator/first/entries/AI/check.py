"""Standalone differential checks for job-local reuse."""

from random import Random

from candidate import run


def fresh(score, post, k, payload):
    initial, frames = payload
    state = dict(initial)
    answers = []
    for changes, items in frames:
        for name, replacement in changes:
            state[name] = replacement
        values = []
        for item in items:
            raw = score(item, state.__getitem__) if initial else score(item)
            values.append(post(raw))
        if k:
            order = sorted(range(len(items)), key=lambda pos: (-values[pos], pos))
            answers.append(tuple(order[:k]))
        else:
            answers.append(tuple(values))
    return tuple(answers)


def compare(score, post, k, payload, hand=None):
    original = repr(payload)
    expected = fresh(score, post, k, payload)
    if hand is not None:
        assert hand == expected
    actual = run(score, post, k, payload)
    assert type(actual) is tuple
    assert all(type(row) is tuple and all(type(x) is int for x in row)
               for row in actual)
    assert actual == expected, (k, payload, expected, actual)
    assert repr(payload) == original


def identity(x):
    return x


def half(x):
    return x // 2


def switch(x, read):
    if x == 0:
        return 0
    name = "a" if read("gate") else "b"
    return x * (read(name) + read(name))


def nested(x, read):
    if x % 5 == 0:
        return -x
    names = ("a", "b", "c")
    name = names[(x + read("gate")) % 3]
    scale = read(names[read(name) % 3])
    result = x * scale - read(name)
    return result + read("offset") if result < 0 else result


def plain(x):
    return x * x - 47 if x % 3 else -x


def ties(x):
    return (x // 11) % 7 - 4


def hand_checks():
    state = (("gate", 0), ("a", 2), ("b", 2), ("unused", 0))
    compare(identity, identity, 0, ((), ()), ())
    compare(switch, half, 0, (state, ()), ())
    compare(identity, identity, 2, ((), (((), (4, 7, 4)),)), ((1, 0),))
    compare(identity, identity, 0, ((), (((), ()),)), ((),))
    compare(switch, half, 0, (state, (((("b", -3),), (2,)),)), ((-6,),))

    # Changing the gate preserves the result but changes the next relevant read.
    batch = (2, 0, -4, 2)
    changes = ((), (("gate", 1),), (("a", -1),), (("unused", 7),),
               (("a", 0),), (("gate", 0),), (("b", -1),), ())
    frames = tuple((edits, batch) for edits in changes)
    a, b, c = (4, 0, -8, 4), (-2, 0, 4, -2), (0,) * 4
    compare(switch, half, 0, (state, frames), (a, a, b, b, c, a, b, b))
    x, y, z = (0, 3), (2, 1), (0, 1)
    compare(switch, half, 2, (state, frames), (x, x, y, y, z, x, y, y))
    frames = (((), batch), ((("b", -1),), ()), ((), batch))
    compare(switch, half, 0, (state, frames), (a, (), b))


def bursts():
    big = 2 ** 173 + 19
    main = (big, -big, 0, 2, 2, 3, -1, 6) * 14
    orders = (main, main, main[4:52], main[::-1], (big,) * 70, main,
              tuple(range(-50, 60)), main, main[::-1], main)
    state = (("a", -1), ("b", big), ("gate", 1))
    fixed = tuple(((), items) for items in orders)
    first_write = (((("a", -big),), main),) + fixed[1:]
    changing = tuple(((("a", 1 if items == main else -i),), items)
                     for i, items in enumerate(orders))
    for k in (0, 1, 2, 19, 48):
        compare(plain, ties, k, ((), fixed))
        compare(plain, identity, k, ((), fixed[:2]))
        compare(switch, half, k, (state, first_write))
        compare(switch, half, k, (state, changing))
        compare(plain, lambda value: -big, k, ((), (((), main),)))
        compare(switch, half, k, (state, (((), (big,) * 64),)))
    compare(plain, identity, 0, ((), fixed + (((), ()), ((), (big,)))))
    changing = tuple(((("a", a),), main) for a in (1, 2, 3, 4, 1, 4, 5, 4, 5))
    for k in (0, 3):
        compare(switch, half, k, (state, changing))


def random_checks():
    big = 10 ** 60
    values = (-big, -5, -2, -1, 0, 0, 1, 3, 9, big)
    names = ("gate", "a", "b", "c", "offset", "idle")
    for seed in (19, 743):
        rng = Random(seed)
        for watch in (False, True):
            for trial in range(36):
                k = rng.choice((0, 0, 1, 2, 5, 10))
                initial = tuple((s, rng.choice(values)) for s in names) if watch else ()
                frames = []
                for step in range(rng.randrange(1, 15)):
                    edits = ()
                    if watch and (step == 0 or trial % 5):
                        changed = rng.sample(names, rng.choice((0, 1, 2, len(names))))
                        edits = tuple((s, rng.choice(values)) for s in changed)
                    if frames and rng.randrange(2):
                        items = tuple(list(rng.choice(frames)[1]))
                    else:
                        n = max(k, rng.choice((0, 1, 3, 7, 8, 15, 39, 67)))
                        if rng.randrange(3):
                            items = tuple(rng.choice(values) for _ in range(n))
                        else:
                            items = tuple(rng.sample(range(-100, 100), n))
                    frames.append((edits, items))
                compare(nested if watch else plain, rng.choice((identity, ties)),
                        k, (initial, tuple(frames)))


if __name__ == "__main__":
    hand_checks()
    bursts()
    random_checks()
