"""Differential checks using a complete evaluation and stable full ordering."""

from random import Random

from candidate import run


def reference(score, post, k, payload):
    initial, frames = payload
    state = dict(initial)
    answers = []
    for changes, items in frames:
        for name, value in changes:
            state[name] = value
        values = []
        for x in items:
            raw = score(x, state.__getitem__) if initial else score(x)
            values.append(post(raw))
        if k:
            ordered = sorted(range(len(items)), key=lambda p: (-values[p], p))
            answers.append(tuple(ordered[:k]))
        else:
            answers.append(tuple(values))
    return tuple(answers)


def verify(score, post, payload, ks):
    for k in ks:
        want = reference(score, post, k, payload)
        got = run(score, post, k, payload)
        assert type(got) is tuple and got == want, (k, got, want)
        assert all(type(row) is tuple and all(type(x) is int for x in row)
                   for row in got)


def same(x):
    return x


def route(x, read):
    if x % 13 == 0:
        return -x
    column = str(x % 7)
    mode = read("route")
    if (mode + x) % 3 == 0:
        return read("a" + column) + read("route") - mode
    if read("b" + column) < 0:
        return x - read("a" + column)
    return read("b" + column) + read("b" + column) - x


def folded(value):
    return -(value % 23) ** 2


def switch(x, read):
    return read("red" if read("flag") else "blue") + x


def directed():
    big = 1 << 289
    initial = (("flag", 0), ("red", 7), ("blue", 7), ("spare", 0))
    verify(same, same, ((), ()), (0, 1))
    verify(switch, same, (initial, ()), (0, 1))
    verify(same, same, ((), (((), ()), ((), ()))), (0,))
    verify(same, same, ((), (((), (4, 7, 4)),)), (0, 1, 2, 3))
    verify(same, same, ((), (((), (-big,)),)), (0, 1))
    verify(switch, same, (initial, (((("blue", -big),), (big,)),)), (0, 1))
    verify(switch, same, (initial, (((), ()), ((("flag", 1),), ()))), (0,))

    a = tuple(range(97))
    b = (big, -big, 7, -2) * 27
    c = (4, 3, 5, 0, 2, 1) + a
    static = (((), a), ((), c), ((), c), ((), b), ((), a))
    verify(same, folded, ((), static), (0, 1, 5, 97))
    verify(switch, folded, (initial, static), (0, 1, 5, 97))
    verify(same, same, ((), (((), b),)), (0, 1, 5, 108))

    # Switch to an equally valued input, then change only the new dependency.
    frames = (
        ((), a), ((("flag", 1),), a), ((("red", -big),), a),
        ((("blue", big),), b), ((("red", 5),), c), ((), a),
        ((("flag", 0),), b), ((("flag", 0),), a), ((("blue", 0),), b),
        ((("blue", big),), a), ((("spare", -8),), a), ((), b),
    )
    verify(switch, same, (initial, frames), (0, 1, 4, 97))

    # Two top positions in a late block. Test earlier and later boundary ties,
    # promotion, demotion, and simultaneous changes to several blocks.
    def slot(x, read):
        return read(str(x))

    positions = tuple(range(131))
    start = tuple((str(i), 7 if i in (64, 65) else -10) for i in positions)
    updates = (
        (), (("98", 7),), (("3", 7),), (("3", -big),), (("64", -big),),
        (("130", big), ("0", -8), ("65", 0)), (("130", 1),),
        (("0", 7), ("1", 7), ("64", 7), ("98", -20)),
    )
    frames = tuple((delta, positions) for delta in updates)
    verify(slot, same, (start, frames), (0, 1, 2, 3, 10, 11, 131))
    compact = (1,) * 35 + positions + positions[::-1]
    verify(slot, same, (start, tuple((delta, compact) for delta in updates)),
           (0, 1, 2, 49, len(compact)))


def generated():
    rand = Random(317)
    names = ("route", "unused") + tuple(p + str(i) for p in "ab" for i in range(7))
    huge = 1 << 521

    def number():
        return rand.choice((0, 1, -1, huge, -huge, rand.randrange(-200, 201)))

    def batch(lo):
        n = rand.randrange(lo, 101)
        if rand.randrange(2):
            return tuple(number() for _ in range(n))
        return tuple(rand.sample(range(-200, 201), n))

    for case in range(100):
        lo = rand.choice((0, 1, 5, 29))
        initial = tuple((name, number()) for name in names)
        pool = [batch(lo) for _ in range(3)]
        frames = []
        items = pool[0]
        for _ in range(rand.randrange(1, 18)):
            if rand.randrange(3):
                items = rand.choice(pool) if rand.randrange(4) else batch(lo)
            count = rand.choice((0, 1, 2, len(names)))
            delta = tuple((name, number()) for name in rand.sample(names, count))
            frames.append((delta, items))
        minimum = min(len(items) for _, items in frames)
        ks = {0, min(1, minimum), min(3, minimum), minimum, rand.randrange(minimum + 1)}
        post = folded if case % 2 else same
        plain = tuple(((), items) for _, items in frames)
        verify(route, post, (initial, tuple(frames)), ks)
        verify(same, post, ((), plain), ks)
        if case % 4 == 0:
            verify(route, post, (initial, plain), ks)


if __name__ == "__main__":
    directed()
    generated()
    print("Directed checks and 100 seeded cases passed.")
