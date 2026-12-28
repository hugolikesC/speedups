"""Compare complete immutable replies with an independent full calculation."""

from random import Random

from candidate import run


def fresh(score, post, k, payload):
    initial, frames = payload
    state = dict(initial)
    answers = []
    for edits, items in frames:
        for name, replacement in edits:
            state[name] = replacement
        values = []
        for item in items:
            raw = score(item, lambda name: state[name]) if initial else score(item)
            values.append(post(raw))
        if k:
            pairs = sorted((-value, i) for i, value in enumerate(values))
            answers.append(tuple(i for _, i in pairs[:k]))
        else:
            answers.append(tuple(values))
    return tuple(answers)


def check(score, post, payload):
    frames = payload[1]
    limit = min((len(items) for _, items in frames), default=1)
    ks = {0, limit, limit // 2, min(1, limit), min(3, limit)}
    saved = []
    for k in sorted(ks):
        expected = fresh(score, post, k, payload)
        got = run(score, post, k, payload)
        assert type(got) is tuple
        assert all(type(row) is tuple and all(type(x) is int for x in row)
                   for row in got)
        assert got == expected, (k, payload, expected, got)
        saved.append((got, expected))
    for got, expected in saved:
        assert got == expected
    return len(ks)


def identity(x):
    return x


def choose(x, read):
    if x % 5 == 0:
        return -x
    branch = (read("gate") + x) % 2
    bias = read("left" if branch else "right")
    if bias < 0:
        bias += read("extra") + read("gate")
    return bias - x * x


def cell(x, read):
    return read(str(x))


def fixed_cases():
    big = 2 ** 1200
    state = (("gate", 1), ("left", 4), ("right", 4), ("extra", -big))
    case = ((), (((), (4, 7, 4)),))
    assert run(identity, identity, 2, case) == ((1, 0),)
    total = check(identity, identity, case)
    total += check(identity, identity, ((), ()))
    total += check(choose, identity, (state, ()))
    total += check(identity, identity, ((), (((), ()), ((), (-1,)), ((), ()))))
    total += check(choose, identity, (state, (((("gate", 2),), ()), ((), ()))))
    total += check(choose, identity, (state, (((("gate", 0),), (1,)),)))
    total += check(choose, identity, (state, (
        ((), (-9,) * 12), ((("left", -5),), (-9,) * 12), ((), (2,) * 9))))
    items = (big, -1, -2, big, 0, -big, -1, big - 1)
    total += check(identity, identity, ((), (((), items), ((), items[::-1]))))
    total += check(identity, lambda x: -17, ((), (((), items),) * 4))

    # The selector switches fields without changing the current result.
    # Some cached items expire while they are absent from the layout.
    both = (1, 2, 1, 2, 0, 5, 1, 2)
    part = (2, 5, 2, 0)
    changes = (
        ((), both), ((("gate", 0),), both), ((("gate", 0),), both),
        ((("left", -2),), both), ((), part), ((("extra", big),), part),
        ((("left", -3),), part), ((), both), ((("right", 0),), both),
        ((("gate", 1), ("left", 8), ("right", -2)), both[::-1]),
        ((("extra", 0),), both), ((), both),
    )
    total += check(choose, identity, (state, changes))
    total += check(choose, lambda x: x // 7, (state, changes))

    ids = tuple(range(16))
    base = tuple((str(i), 0) for i in ids)
    for layout in (ids, ids + ids):
        revisions = [((), layout)]
        for t in range(1, 33):
            revisions.append((((str(t % 16), t),), tuple(list(layout))))
        total += check(cell, identity, (base, tuple(revisions)))

    # A change below the cutoff is invisible until a winner falls.
    levels = tuple((str(i), 100 - 10 * i) for i in ids)
    revisions = tuple((edits, ids) for edits in (
        (), (("12", 79),), (("1", -1),), (("12", 80),), (("0", 80),),
        (("3", 80), ("2", -80)), (("12", 121),), (("12", 121),),
    ))
    total += check(cell, identity, (levels, revisions))

    # Enter a dense invalidation phase, then recover sparse updates.
    revisions = [((("bias", t),), ids) for t in range(10)]
    revisions += [(((str(i), -i),), ids) for i in range(3, 12)]
    revisions += [((), tuple(range(50, 110))), ((), ids), ((), ids)]
    state = base + (("bias", 0),) + tuple((str(i), i) for i in range(50, 110))
    total += check(lambda x, read: read("bias") + cell(x, read), identity,
                   (state, tuple(revisions)))
    return total


def random_cases():
    rng = Random(312)
    keys = ("left", "right", "extra", "gate")
    pool = (*range(-13, 14), 2 ** 450, -(2 ** 477))
    total = 0
    for case in range(64):
        state = tuple((key, rng.randint(-5, 5)) for key in keys)
        minimum = case % 6
        layout = ()
        watch = []
        plain = []
        for t in range(rng.randint(1, 20)):
            mode = rng.randrange(6)
            if not t or mode == 0:
                layout = tuple(rng.choices(pool, k=rng.randint(minimum, 40)))
            elif mode == 1:
                layout = layout[::-1]
            elif mode == 2 and layout:
                i = rng.randrange(len(layout))
                layout = layout[:i] + (rng.choice(pool),) + layout[i+1:]
            writes = tuple((key, rng.randint(-5, 5)) for key in keys
                           if rng.randrange(3) == 0)
            watch.append((writes, layout))
            plain.append(((), layout))
        total += check(choose, lambda x: x // 3, (state, tuple(watch)))
        total += check(lambda x: x * (1 - x), abs, ((), tuple(plain)))
    return total


if __name__ == "__main__":
    print("Passed", fixed_cases() + random_cases(), "full-job comparisons")
