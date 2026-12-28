"""Full replay of every requested position with an independent tie rule."""

from random import Random

from candidate import run


def direct(score, post, k, payload):
    initial, frames = payload
    fields = dict(initial)
    out = []
    for changes, items in frames:
        fields.update(changes)
        if initial:
            values = [post(score(x, fields.__getitem__)) for x in items]
        else:
            values = [post(score(x)) for x in items]
        if k:
            ordered = sorted(range(len(values)), key=lambda i: (-values[i], i))
            out.append(tuple(ordered[:k]))
        else:
            out.append(tuple(values))
    return tuple(out)


def check(score, post, k, payload, expected=None):
    initial, frames = payload
    before = (tuple((a, b) for a, b in initial),
              tuple((tuple((a, b) for a, b in edits), tuple(x for x in keys))
                    for edits, keys in frames))
    want = direct(score, post, k, payload)
    if expected is not None:
        assert want == expected
    result = run(score, post, k, payload)
    assert type(result) is tuple
    assert all(type(row) is tuple and all(type(x) is int for x in row) for row in result)
    if result != want:
        raise AssertionError((k, payload, result, want))
    assert payload == before
    return result


def identity(x):
    return x


def branch(x, read):
    if x < 0:
        return x
    if x == 0:
        field = "a" if read("gate") == 0 else "b"
        return read(field) + read(field)
    if x == 1:
        return read("constant")
    return read("low")


def bands(value):
    return value // 10


def examples():
    initial = (("gate", 0), ("a", -9), ("b", 51), ("constant", 110), ("low", 80))
    keys = (2, 0, 1, 0, -8)
    updates = ((("a", 50),), (("gate", 1),), (("low", 90),), (("low", 100),),
               (("b", 60),), (("a", 25),), (("gate", 0),), (("gate", 0),))
    payload = initial, tuple((changes, keys) for changes in updates)
    ranks = ((2, 1), (2, 1), (2, 1), (2, 0), (1, 3), (1, 3), (2, 0), (2, 0))
    saved = check(branch, bands, 2, payload, ranks)
    check(branch, bands, 0, payload)
    check(identity, identity, 2, ((), (((), (4, 7, 4)),)), ((1, 0),))
    for init, score in (((), identity), (initial, branch)):
        check(score, identity, 0, (init, ()), ())
        check(score, identity, 1, (init, ()), ())
        check(score, bands, 0, (init, (((), ()), ((), ()))), ((), ()))
        check(score, identity, 1, (init, (((), (-3,)),)), ((0,),))
        for k in (0, 1, 6, 12):
            check(score, bands, k, (init, (((), (0, -1, 1) * 4),)))
    # Expirations of absent keys, changes committed on empty requests,
    # restoration, and values much wider than a machine integer.
    huge = 1 << 501
    check(branch, bands, 0, (initial, (
        ((), keys), ((), (1,)), ((("a", huge),), (1,)), ((("gate", 1),), ()),
        ((("b", -huge),), ()), ((), keys), ((("gate", 0),), keys))))
    check(identity, identity, 3, ((), (((), (huge, -huge, huge + 1, huge)),)),
          ((2, 0, 3),))
    assert saved == ranks


def watched(x, read):
    if x % 5 == 0:
        return x
    name = str((x + read("gate")) % 9)
    if read(name) < 0:
        return x + read(name) * read("8")
    return read(name) - x + read("gate")


def plain(x):
    return (x * x + x) // 7


def project(x):
    return x // 4 if x % 3 else -x


def randomized():
    count = 0
    names = ("gate",) + tuple(map(str, range(9)))
    pool = (0, -1, -2, 1 << 170, -(1 << 181)) + tuple(range(-7, 17))
    for seed in (1, 2):
        rng = Random(seed)
        for score, width in ((plain, 0), (watched, 0), (watched, 2), (watched, 9)):
            for minimum in (0, 5):
                for _ in range(5):
                    state = {name: rng.randrange(-4, 5) for name in names}
                    initial = tuple(state.items()) if score is watched else ()
                    items = ()
                    frames = []
                    for t in range(15):
                        if t % 4 == 0:
                            items = tuple(rng.choice(pool) for _ in range(rng.randrange(minimum, 34)))
                        elif t % 4 == 3:
                            items = tuple(reversed(items))
                        patch = []
                        for name in rng.sample(names, width):
                            if rng.randrange(3):
                                state[name] = rng.choice(pool)
                            patch.append((name, state[name]))
                        frames.append((tuple(patch), items))
                    for k in ((0, 1, 5) if minimum else (0,)):
                        check(score, project, k, (initial, tuple(frames)))
                        count += 1
    return count


def repeated(x, read):
    field = str(x % 16)
    return x + read(field) + read(field)


if __name__ == "__main__":
    examples()
    initial = tuple((str(x), 0) for x in range(16))
    rows = tuple(range(32)) * 2
    frames = tuple(((("0", i),), rows) for i in range(8))
    for k in (0, 4):
        check(repeated, bands, k, (initial, frames))
    print("PASS: hand and boundary examples,", randomized(), "random jobs")
