"""Small differential checks against independent per-position evaluation."""

from random import Random

from candidate import run


def reference(score, post, k, payload):
    initial, frames = payload
    fields = dict(initial)
    output = []
    for changes, items in frames:
        fields.update(changes)
        if initial:
            values = [post(score(x, fields.__getitem__)) for x in items]
        else:
            values = [post(score(x)) for x in items]
        if k:
            values = sorted(range(len(items)), key=lambda i: (-values[i], i))[:k]
        output.append(tuple(values))
    return tuple(output)


def compare(score, post, k, payload):
    expected = reference(score, post, k, payload)
    actual = run(score, post, k, payload)
    assert type(actual) is tuple and actual == expected, (actual, expected)
    assert all(type(reply) is tuple and all(type(x) is int for x in reply)
               for reply in actual)


def identity(x):
    return x


def shifted(x, read):
    if x % 7 == 0:
        return x
    name = "low" if (read("switch") + x) % 2 else "high"
    y = read(name)
    if y < 0:
        return x + y + read("offset")
    return x - read(name)


def hand():
    assert run(identity, identity, 2, ((), (((), (4, 7, 4)),))) == ((1, 0),)
    assert run(identity, identity, 0, ((), (((), ()),))) == ((),)
    initial = (("low", 3), ("high", 3), ("offset", -7), ("switch", 0))
    compare(shifted, identity, 0, (initial, ()))
    compare(identity, identity, 1, ((), ()))
    for n in (1, 8, 75):
        for k in (0, 1, n):
            compare(shifted, identity, k,
                    (initial, (((("low", -8),), (1,) * n),)))
    # Equal branch results on the switch must still install the new reads.
    items = (1, 1, 2, 7, 2, 7) * 8
    edits = ((), (("switch", 1),), (("high", -5),), (("offset", 100),),
             (("offset", 100),), (("high", -1), ("switch", 0)), (),
             (("high", 21), ("offset", 1 << 140)))
    frames = tuple((batch, items) for batch in edits)
    for k in (0, 1, 4, len(items)):
        compare(shifted, identity, k, (initial, frames))
    compare(shifted, identity, 0, (initial, (((), ()),) + frames + (((), ()),)))


def decisions():
    # Cross both hit thresholds exactly and on either side.
    for distinct in (1, 4, 6, 23, 24, 25, 32):
        prefix = tuple(i % distinct for i in range(32))
        suffix = (-(1 << 155), 1 << 200, -1, 2, -2, 2, -7) * 11
        items = prefix + suffix
        for score in (identity, lambda x: x % 2, lambda x: x % 3):
            for k in (0, 1, 5, 19, len(items)):
                compare(score, lambda y: -y, k, ((), (((), items),)))
                compare(score, identity, k,
                        ((), (((), prefix), ((), suffix), ((), items))))
    initial = (("low", 3), ("high", 8), ("switch", 1), ("offset", 0))
    a, b = tuple(range(90)), tuple(range(90, 180))
    frames = (((), a), ((("switch", 0),), b),
              ((("high", -19),), a), ((("offset", 25),), a))
    for k in (0, 2, 30):
        compare(shifted, identity, k, (initial, frames))
        compare(shifted, identity, k, (initial, (frames[1],)))


def randomized():
    for seed in (1, 2):
        rng = Random(seed)
        domain = tuple(range(-15, 20)) + (-(1 << 137), 1 << 158)
        names = ("low", "high", "offset", "switch")
        for watched in (False, True):
            for _ in range(48):
                initial = tuple((key, rng.choice(domain)) for key in names) if watched else ()
                k = rng.choice((0, 1, 2, 7))
                frames = []
                for j in range(rng.choice((1, 2, 3, 7))):
                    changes = ()
                    if watched:
                        chosen = rng.sample(names, rng.choice((0, 1, 1, 2, 4)))
                        changes = tuple((name, rng.choice(domain)) for name in chosen)
                    if j and rng.randrange(3) == 0:
                        items = frames[-1][1]
                    else:
                        n = rng.randint(k, 101)
                        pool = rng.choice((domain, domain[:4], range(-200, 200)))
                        items = tuple(rng.choices(pool, k=n))
                    frames.append((changes, items))
                score = shifted if watched else identity
                post = rng.choice((identity, lambda y: y // 9, lambda y: int(y < 0)))
                compare(score, post, k, (initial, tuple(frames)))


if __name__ == "__main__":
    hand()
    decisions()
    randomized()
