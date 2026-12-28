"""Differential checks for the single-job planner."""

from random import Random

from candidate import run


BIG = 2 ** 233 + 17
SPECIAL = (-BIG, -2, -1, 0, 1, 2, 2 ** 61 - 1, BIG)
INITIAL = (("left", 5), ("right", 5), ("route", 0), ("offset", -3),
           ("idle", 0), ("limit", 0), ("gain", 1), ("shift", BIG))


def identity(x):
    return x


def mapped(x):
    return x % 13 - 6


def finish(x):
    return -x if x % 5 == 0 else x % 7 - 4


def watch(x, read):
    if not x % 9:
        return -x
    value = x + read("offset")
    if x % 4 == 1:
        name = "left" if read("route") % 2 else "right"
        value += read(name) + read(name=name)
    elif x % 4 == 2 and x > read("limit"):
        value *= read("gain")
    elif x % 4 == 3:
        value -= read("shift")
    return value


def reference(score, post, k, payload):
    initial, frames = payload
    state = dict(initial)
    answers = []
    for edits, items in frames:
        state.update(edits)
        if initial:
            out = [post(score(x, lambda name: state[name])) for x in items]
        else:
            out = [post(score(x)) for x in items]
        if k:
            out = sorted(range(len(out)), key=lambda p: (-out[p], p))[:k]
        answers.append(tuple(out))
    return tuple(answers)


def compare(score, post, k, initial, frames):
    payload = initial, frames
    expected = reference(score, post, k, payload)
    actual = run(score, post, k, payload)
    assert type(actual) is tuple
    assert all(type(row) is tuple and all(type(x) is int for x in row) for row in actual)
    assert actual == expected, (k, expected, actual)
    return actual


def edges():
    assert compare(identity, identity, 2, (), (((), (4, 7, 4)),)) == ((1, 0),)
    assert compare(identity, identity, 0, (), ()) == ()
    assert compare(watch, finish, 0, INITIAL, ()) == ()
    assert compare(watch, finish, 1, INITIAL, ()) == ()
    assert compare(watch, finish, 0, INITIAL, (((), ()),)) == ((),)
    assert compare(identity, identity, 1, (), (((), (-BIG,)),)) == ((0,),)
    single = (((("right", -6),), (1,)),)
    assert compare(watch, identity, 0, INITIAL, single) == ((-14,),)
    for width in (1, 11, 12, 47, 48, 49, 97):
        items = tuple(i % 4 - 2 for i in range(width))
        for k in (0, 1, width):
            compare(identity, finish, k, (), (((), items),))
            compare(watch, finish, k, INITIAL, (((("shift", -BIG),), items),))
    compare(watch, identity, 0, INITIAL,
            (((), SPECIAL), ((("left", 44), ("route", 1)), ()),
             ((("right", -8),), ()), ((), SPECIAL), ((), ())))


def rank_boundary():
    def score(x, read):
        return read("limit") if x == 0 else min(0, 2 - x)

    items = tuple(range(80)) + (0, 1, 2)
    frames = tuple(((("limit", value),), items) for value in (-4, -3, -1, 0, 1, -BIG))
    expected = ((1, 2), (1, 2), (1, 2), (0, 1), (0, 80), (1, 2))
    assert compare(score, identity, 2, INITIAL, frames) == expected


def transitions():
    xs = tuple(range(-54, 83)) + SPECIAL
    changes = ((), (("idle", 1),), (("route", 1),), (("right", -20),),
               (("left", BIG),), (("left", BIG),), (("route", 0), ("gain", -1)),
               (("limit", 100),), (("offset", 7),), (("offset", -10),),
               (("limit", -BIG),), (("gain", 0),))
    frames = tuple((edit, xs) for edit in changes)
    frames += (((), xs[::-1]), ((("left", -3),), xs + xs[:17]),
               ((("route", 1),), xs), ((), xs[1:]), ((), xs[:24]))
    for k in (0, 1, 4, 24):
        compare(watch, finish, k, INITIAL, frames)
        compare(watch, identity, k, INITIAL, frames)

    rotated = tuple((edit, xs[i:] + xs[:i]) for i, edit in enumerate(changes))
    for k in (0, 1, 3):
        compare(watch, finish, k, INITIAL, rotated)
    large = tuple(range(192))
    compare(identity, finish, 0, (), (((), tuple(range(8)) * 24),))
    compare(mapped, finish, 0, (), (((), large),))
    repeat = SPECIAL * 41
    batches = (large, large[::-1], large, large[:10], repeat, large[60:],
               (0,) * 130, large + large, SPECIAL, repeat[::-1], large)
    for k in (0, 1, 3, 8):
        for fn in (identity, mapped):
            compare(fn, finish, k, (), tuple(((), batch) for batch in batches))


def randomized():
    rng = Random(75123)
    for trial in range(64):
        use_fields = trial % 2
        initial = INITIAL if use_fields else ()
        k = rng.choice((0, 0, 1, 2, 5, 15))
        items = tuple(range(72))
        frames = []
        for _ in range(14):
            mode = rng.randrange(7)
            if mode == 0:
                items = tuple(reversed(items))
            elif mode == 1:
                items = tuple(rng.choice(SPECIAL) for _ in range(rng.randint(k, 120)))
            elif mode == 2:
                items = tuple(rng.sample(range(-120, 120), rng.randint(k, 120)))
            elif mode == 3:
                items = tuple(rng.randrange(-12, 13) for _ in range(rng.randint(k, 120)))
            count = rng.choice((0, 1, 1, 2, len(initial))) if initial else 0
            edits = tuple((name, rng.choice(SPECIAL))
                          for name, _ in rng.sample(initial, count))
            frames.append((edits, items))
        score = watch if use_fields else rng.choice((mapped, identity))
        compare(score, rng.choice((finish, identity)), k, initial, tuple(frames))


if __name__ == "__main__":
    edges()
    rank_boundary()
    transitions()
    randomized()
