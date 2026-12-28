"""Differential checks for complete ordered answers, including tie repairs."""

from itertools import product
from random import Random

from candidate import run


def direct(score, post, k, payload):
    initial, frames = payload
    fields = dict(initial)
    result = []
    for changes, items in frames:
        fields.update(changes)
        values = []
        for item in items:
            if initial:
                raw = score(item, fields.__getitem__)
            else:
                raw = score(item)
            values.append(post(raw))
        if k:
            order = sorted(range(len(items)), key=lambda i: (-values[i], i))
            result.append(tuple(order[:k]))
        else:
            result.append(tuple(values))
    return tuple(result)


def compare(score, post, payload, ks):
    for k in ks:
        expected = direct(score, post, k, payload)
        actual = run(score, post, k, payload)
        assert type(actual) is tuple
        assert all(type(row) is tuple and all(type(x) is int for x in row)
                   for row in actual)
        assert actual == expected, (payload, k, expected, actual)


def identity(x):
    return x


def plain(x):
    return x * x - 11 * x


def bucket(x):
    return (x // 3) % 13 - 8


class Conditional:
    __hash__ = None

    def __call__(self, x, read):
        if x % 7 == 0:
            return -x
        flag = 'switch' + str(x % 3)
        arm = 'b' if read(flag) % 2 else 'a'
        key = arm + str(x % 8)
        return x + read(key) * 2 - read(key) + read(flag) // 2


def basics():
    watched = Conditional()
    initial = (('switch0', 0), ('switch1', 0), ('switch2', 0))
    initial += tuple((arm + str(i), i) for arm in 'ab' for i in range(8))
    compare(plain, bucket, ((), ()), (0, 3))
    compare(watched, bucket, (initial, ()), (0, 1))
    assert run(identity, identity, 2, ((), (((), (4, 7, 4)),))) == ((1, 0),)
    compare(plain, identity, ((), (((), (-5,)),)), (0, 1))
    compare(watched, identity, (initial, (((('switch1', -9),), (1,)),)), (0, 1))
    big = 1 << 521
    items = (big, -big, 5, 5, 5, big, -big, -2) * 12
    frames = (((), items), ((), items[::-1]), ((), items), ((), (5,) * 96))
    compare(plain, identity, ((), frames), (0, 1, 2, 24, 96))
    compare(identity, lambda x: -big, ((), frames), (0, 1, 3, 95, 96))
    # Both arms initially agree. The read set still changes on switching.
    board = (1, 0, 1, 2) + tuple(range(7, 112, 7))
    frames = (((), board), ((('switch1', 1),), board),
              ((('b1', big),), board), ((('a1', -big),), board),
              ((('switch1', 0),), board), ((('switch1', 0),), board),
              ((('switch1', 1), ('b1', -88)), board), ((), board[::-1]))
    compare(watched, identity, (initial, frames), (0, 1, 3, 19))
    gap = (((('b1', 17),), ()), ((), ()), ((('switch1', 1),), (1,)))
    compare(watched, identity, (initial, frames + gap), (0,))
    return initial


def points(x, read):
    return read('p' + str(x))


def ranking():
    marks = (30, 20, 20, -7) + (-10,) * 76
    initial = tuple(('p' + str(i), v) for i, v in enumerate(marks))
    items = tuple(range(80))
    repeated = (1, 6, 1, 6) + items[4:]
    frames = (
        ((), items),
        ((('p1', -7), ('p3', 20)), items),
        ((('p6', 17),), items),
        ((('p0', 10), ('p2', -1), ('p3', 15)), items),
        ((('p1', 17),), items),
        ((), repeated),
        ((('p3', 90), ('p6', -4)), repeated),
        ((('p1', 0),), repeated),
        ((), items),
    )
    # The runner-up moves from position 1 to 2. Position 3 just tied both.
    assert run(points, identity, 2, (initial, frames))[:2] == ((0, 1), (0, 2))
    compare(points, identity, (initial, frames), (0, 1, 2, 5, 10, 80))
    # Exhaust all ternary changes of three challengers around a tied boundary.
    for a, b, c in product((-1, 0, 1), repeat=3):
        board = items[4:]
        edit = (('p4', a - 10), ('p8', b - 10), ('p16', c - 10))
        undo = tuple((key, -10) for key, _ in edit)
        job = (initial, (((), board), (edit, board), (undo, board)))
        compare(points, identity, job, (0, 1, 2, 4))


def shifts():
    def adjusted(x, read):
        return points(x, read) + read('global') * (x % 3)

    keys = tuple(range(112))
    fields = (('global', 4),) + tuple(('p' + str(x), x - 16) for x in keys)
    edits = ((), (('p2', 67),), (('global', -18),), (('global', 0),),
             (('p15', 9),), (('p26', 55),), (('p4', 3),), (('p5', 77),),
             (('global', 1),), (('global', 1),), (('p0', -580),))
    frames = tuple((delta, keys) for delta in edits)
    compare(adjusted, bucket, (fields, frames), (0, 1, 2, 6, 48, 112))
    short = (((), (7, 9, 7, 9, 7, 12)),)
    compare(adjusted, bucket, (fields, short), (0, 1, 3, 6))
    # The final two frames change the field of a previously absent item.
    old = keys[:-2]
    new = keys[2:]
    frames = (((), old), ((), new), ((('p1', 1000),), new),
              ((('p1', 1200),), old))
    compare(points, identity, (fields, frames), (0, 1, 3))


def fuzz(initial):
    rng = Random(93761)
    names = tuple(key for key, _ in initial)
    watched = Conditional()
    for job in range(180):
        fields = initial if job % 2 else ()
        frames = []
        board = ()
        minimum = rng.choice((0, 1, 5, 32))
        for turn in range(rng.randint(1, 18)):
            edits = ()
            if fields:
                count = rng.choice((0, 1, 1, 2, len(fields)))
                edits = tuple((key, rng.randint(-12, 12))
                              for key in rng.sample(names, count))
            if not turn or rng.randrange(4) == 0:
                width = rng.choice((3, 40, 5000))
                n = rng.choice((minimum, rng.randint(minimum, 140)))
                board = tuple(rng.randint(-width, width) for _ in range(n))
            elif board and rng.randrange(4) == 0:
                i = rng.randrange(len(board))
                board = board[:i] + (rng.getrandbits(140),) + board[i + 1:]
            frames.append((edits, board))
        n = min(len(items) for _, items in frames)
        ks = sorted({0, min(n, 1), min(n, 4), n // 2, n})
        compare(watched if fields else plain, bucket, (fields, tuple(frames)), ks)


if __name__ == '__main__':
    initial = basics()
    ranking()
    shifts()
    fuzz(initial)
    print('OK  edge cases, sparse ranking, 27 tie edits and 180 seeded jobs')
