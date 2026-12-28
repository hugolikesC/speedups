"""Compare every reply with an independent, uncached calculation."""

from copy import deepcopy
from random import Random

from candidate import run


def reference(score, post, k, payload):
    initial, frames = payload
    fields = dict(initial)
    replies = []
    for changes, items in frames:
        fields.update(changes)
        row = []
        for x in items:
            raw = score(x, fields.__getitem__) if initial else score(x)
            row.append(post(raw))
        if k:
            row = sorted(range(len(row)), key=lambda i: (-row[i], i))[:k]
        replies.append(tuple(row))
    return tuple(replies)


def verify(score, post, payload, ks):
    before = deepcopy(payload)
    saved = []
    for k in ks:
        expected = reference(score, post, k, before)
        got = run(score, post, k, payload)
        assert type(got) is tuple
        assert all(type(row) is tuple and all(type(x) is int for x in row)
                   for row in got)
        assert got == expected, (k, got, expected)
        assert payload == before
        saved.append((got, expected))
    assert all(got == expected for got, expected in saved)


def identity(x):
    return x


def adjust(x, read):
    group = x % 5
    if group == 0:
        return x
    if group == 1:
        return x + read('a') + read('a')
    if group == 2:
        return x - read('b')
    if group == 3:
        return read('a' if read('switch') % 2 else 'b') + x
    return x + read('offset')


def invert(x):
    return -(x % 7)


BIG = 10 ** 90
FIELDS = (('switch', 1), ('a', -2), ('b', -2), ('offset', 0), ('unused', 7))


def boundaries():
    for score, initial in ((identity, ()), (adjust, FIELDS)):
        verify(score, identity, (initial, ()), (0, 1))
        verify(score, identity, (initial, (((), ()),)), (0,))
        changes = (('offset', -BIG),) if initial else ()
        verify(score, identity, (initial, ((changes, (4,)),)), (0, 1))
        verify(score, identity, (initial, (((), (4, 7, 4)),)), (0, 1, 2, 3))
        row = (-BIG, BIG, 6, BIG, -BIG, -1, 2, -1) * 21
        verify(score, abs, (initial, ((changes, row),)), (0, 1, 5, len(row)))
        verify(score, lambda x: -BIG, (initial, ((changes, row),)), (0, 17))
    assert run(identity, identity, 2, ((), (((), (4, 7, 4)),))) == ((1, 0),)


def transitions():
    hot = tuple(range(-10, 10)) * 6
    # Switching equal-valued branches must still register the new reader.
    edits = ((), (('unused', -BIG),), (('switch', 0),), (('b', BIG),),
             (('a', 9),), (('switch', 1),), (('a', 1),), (('a', 1),))
    frames = tuple((change, tuple(list(hot))) for change in edits)
    verify(adjust, identity, (FIELDS, frames), (0, 1, 14, len(hot)))
    verify(adjust, invert, (FIELDS, frames + (((), hot[::-1]),)), (0, 1, 23))

    churn = tuple(((('offset', v),), hot) for v in (-BIG, 1, 2, 3, 3, 4))
    changing = ((), hot), *churn, ((), hot[::-1]), ((('a', 4),), hot)
    verify(lambda x, r: x + r('offset'), identity, (FIELDS, changing), (0, 1, 8))
    verify(adjust, identity, (FIELDS, frames + (
        ((('b', 4), ('switch', 0)), ()), ((), hot),
        ((('b', -17),), (3,)), ((), hot), ((), ()))), (0,))

    wide = tuple(range(128))
    other = tuple(range(128, 256))
    batches = (wide, wide[::-1], wide, hot, other, other[1:] + (999,),
               hot, (9,) * 16, (-7,) * 15, wide, other)
    plain = ((), tuple(((), row) for row in batches))
    verify(identity, invert, plain, (0, 1, 12))
    verify(lambda x: x % 4, abs, plain, (0, 1, 14))
    verify(lambda x: x % 128, identity, ((), (((), wide + wide), ((), other))),
           (0, 3, 20))


def randomized():
    for seed in (1, 2):
        rng = Random(seed)
        for initial, score in (((), lambda x: x % 19 - 8), (FIELDS, adjust)):
            for _ in range(18):
                frames = []
                row = tuple(range(64))
                for step in range(13):
                    names = rng.sample(initial, rng.randrange(len(initial) + 1))
                    changes = tuple((name, rng.choice((-BIG, -3, 0, 1, 4, BIG)))
                                    for name, _ in names)
                    n = rng.choice((7, 15, 16, 47, 48, 49, 71, 127))
                    mode = rng.randrange(5)
                    if mode == 0:
                        row = row[::-1]
                    elif mode == 1:
                        row = tuple(range(step, step + n))
                    elif mode >= 2:
                        width = rng.choice((2, 8, 30, 200))
                        row = tuple(rng.randrange(-width, width) for _ in range(n))
                    frames.append((changes, row))
                verify(score, rng.choice((identity, abs, invert)),
                       (initial, tuple(frames)), (0, 1, 7))


if __name__ == '__main__':
    boundaries()
    transitions()
    randomized()
    print('All differential checks passed.')
