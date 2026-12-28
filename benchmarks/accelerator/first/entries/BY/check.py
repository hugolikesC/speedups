"""Small differential checks of both callback forms."""

from itertools import product
from random import Random

from candidate import run


def reference(score, post, k, payload):
    initial, frames = payload
    state = dict(initial)
    replies = []
    for edits, xs in frames:
        state.update(edits)
        values = []
        for x in xs:
            raw = score(x, state.__getitem__) if initial else score(x)
            values.append(post(raw))
        if k:
            positions = sorted(range(len(xs)), key=lambda j: (-values[j], j))
            replies.append(tuple(positions[:k]))
        else:
            replies.append(tuple(values))
    return tuple(replies)


def verify(payload, score, post):
    size = min((len(xs) for _, xs in payload[1]), default=0)
    for k in sorted({0, min(1, size), min(2, size), size // 2, size}):
        expected = reference(score, post, k, payload)
        actual = run(score, post, k, payload)
        assert type(actual) is tuple
        assert all(type(row) is tuple and all(type(x) is int for x in row)
                   for row in actual)
        assert actual == expected, (k, payload, expected, actual)


BIG = (1 << 213) + 7
INITIAL = (('route', 0), ('a', 3), ('b', 3), ('fixed', -17))


def identity(x):
    return x


def watched(x, read):
    if x % 5 == 0:
        return x
    field = 'a' if (x + read('route')) % 2 else 'b'
    return x + read(field) + read(field) - read('fixed') - read('fixed')


def fold(x):
    return (x * x) % 19 - 27


def special_cases():
    assert run(identity, identity, 2, ((), (((), (4, 7, 4)),))) == ((1, 0),)
    for initial, score in (((), identity), (INITIAL, watched)):
        verify((initial, ()), score, fold)
        first = (('a', BIG),) if initial else ()
        for xs in ((), (-BIG,), (4, 7, 4), (3, -BIG, -3) * 33, tuple(range(91))):
            verify((initial, ((first, xs),)), score, identity)
            verify((initial, ((first, xs),) + (((), xs),) * 11), score, fold)
            verify((initial, ((first, xs), ((), xs[::-1]), ((), xs))), score, identity)

    # A branch switches to an equal value. Later edits must follow the new branch.
    # Include a stale subscription, a missing batch, then a returning item.
    base = (1, 1, 5, -3, BIG, -BIG, 0)
    verify((INITIAL, (
        ((), base), ((('route', 1),), base), ((('b', 17),), base),
        ((('b', 17), ('a', -9)), base), ((), ()), ((('b', 8),), (0,)),
        ((('route', 0),), base), ((('a', 81), ('b', 82)), base),
        ((('b', 82),), base), ((), base[::-1]))), watched, identity)

    # Repeated lower scores move up to a tied cutoff, above it and back down.
    xs = (1, 95, 95, 1, -2) * 16
    edits = (3, 3, 9, 20, 27, 28, 29, 30, 31, -1, -1, BIG, -BIG, -BIG)
    verify((INITIAL, tuple(((('a', a),), xs) for a in edits)), watched, identity)
    verify((INITIAL, (((('b', -80),), xs),) * 40), watched, identity)
    verify((INITIAL, (((), xs), ((('a', 0),), xs[::-1]))), watched, lambda x: 0)

    # Exhaust the no-op, single-field and simultaneous edit choices in three frames.
    choices = ((), (('route', 1),), (('route', 0),), (('a', -7),),
               (('b', 12),), (('route', 0), ('a', 3), ('b', 3)))
    xs = (1, 2, 5, 1, 3)
    for updates in product(choices, repeat=3):
        frames = (((), xs),) + tuple((edit, xs) for edit in updates)
        verify((INITIAL, frames), watched, fold)


def random_cases():
    for seed in (1, 2):
        rng = Random(seed)
        numbers = (-BIG, BIG, -13, -1, 0, 1, 2, 3, 7, 10, 21)
        for i in range(90):
            initial, score = (INITIAL, watched) if i % 3 else ((), fold)
            frames = []
            floor = rng.choice((0, 1, 3, 25))
            xs = ()
            for t in range(rng.randrange(1, 19)):
                if not t or rng.randrange(4) == 0:
                    xs = tuple(rng.choice(numbers) for _ in range(rng.randint(floor, 44)))
                elif rng.randrange(9) == 0:
                    xs = xs[::-1]
                edits = tuple((name, rng.choice(numbers)) for name, _ in initial
                              if rng.randrange(5) == 0)
                frames.append((edits, xs))
            verify((initial, tuple(frames)), score, rng.choice((fold, identity)))


if __name__ == '__main__':
    special_cases()
    random_cases()
    print('Differential checks passed.')
