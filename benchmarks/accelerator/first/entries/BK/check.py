"""Direct differential checks for both callback arities and distribution shifts."""

from random import Random

from candidate import run


def direct(score, post, k, payload):
    initial, frames = payload
    state = dict(initial)
    answers = []
    for edits, items in frames:
        state.update(edits)
        if initial:
            values = [post(score(x, state.__getitem__)) for x in items]
        else:
            values = [post(score(x)) for x in items]
        if k:
            order = sorted(range(len(items)), key=lambda i: (-values[i], i))
            answers.append(tuple(order[:k]))
        else:
            answers.append(tuple(values))
    return tuple(answers)


def check(score, post, payload, counts):
    snapshot = repr(payload)
    for k in counts:
        expected = direct(score, post, k, payload)
        got = run(score, post, k, payload)
        assert type(got) is tuple
        for reply in got:
            assert type(reply) is tuple and all(type(v) is int for v in reply)
        assert got == expected, (k, got, expected)
        assert repr(payload) == snapshot


def identity(x):
    return x


def bucket(x):
    return (x // 3) % 5 - 2


def watch(x, read):
    group = x % 8
    if group == 0:
        return -x
    if group == 1:
        side = 'right' if read('switch') else 'left'
        return x + read(side) + read(side)
    y = read('offset')
    return (x + y) * read('scale') if y % 2 else x - y


INITIAL = (('switch', 0), ('left', 7), ('right', 7), ('offset', -3), ('scale', 4))
BIG = 1 << 220


def edges():
    assert run(identity, identity, 2, ((), (((), (4, 7, 4)),))) == ((1, 0),)
    assert run(watch, identity, 0, (INITIAL, (((('left', -6),), (1, 1)),))) == ((-11, -11),)
    for initial, score in (((), identity), (INITIAL, watch)):
        check(score, identity, (initial, ()), (0, 1))
        check(score, identity, (initial, (((), ()),)), (0,))
        check(score, identity, (initial, (((), (-BIG,)),)), (0, 1))
        tied = ((), (BIG, -BIG, 5, -6) * 24)
        check(score, lambda x: -BIG, (initial, (tied, tied)), (0, 1, 2, 96))
        keys = tuple(range(-40, 40))
        check(score, bucket, (initial, (((), keys), ((), keys[::-1]))), (0, 1, 3, 79))


def transitions():
    a = tuple(range(16)) * 6
    b = tuple(range(80))
    frames = (
        ((), a), ((('switch', 1),), a), ((('left', 99),), a),
        ((('right', BIG),), a), ((('right', BIG),), a[::-1]),
        ((('scale', -8),), a), ((('offset', 0),), a),
        ((('offset', -7), ('left', -BIG)), a[::-1]),
        ((('scale', 9),), b), ((), b[::-1]), ((('offset', 4),), b),
        ((('right', 6),), b), ((), b), ((), a), ((('switch', 0),), a),
    )
    check(watch, identity, (INITIAL, frames), (0, 1, 3, 33, 80))
    check(watch, bucket, (INITIAL, frames[:4] + (((('offset', 8),), ()),) + frames[4:]), (0,))
    # The second order can seed an untracked cache. Any actual edit must expire it.
    check(watch, identity, (INITIAL, (((), b), ((), b[::-1]),
          ((('offset', 5),), b[::-1]), ((('scale', -1),), b))), (0, 2))
    # Multiple disjoint batches with internal duplicates exercise cache resets.
    scans = tuple(((), tuple(range(j, j + 24)) * 2) for j in range(0, 480, 24))
    check(lambda x: x % 4, bucket, ((), scans + scans[:2]), (0, 2, 9))
    # A former loser can tie the boundary at an earlier position.
    repeated = tuple(range(9)) * 8
    ties = tuple(((('low', v),), repeated) for v in (-5, -4, 8, 9, -6, 7, 8))
    check(lambda x, read: x if x else read('low'), identity,
          ((('low', -5),), ties), (0, 1, 3, 8, 9))
    # One job moves from distinct raw values to common bins and back.
    mixed = tuple(((), tuple(range(j, j + 96))) for j in (0, -96, -192, 96, 192))
    check(lambda x: x if x >= 0 else x % 3, bucket, ((), mixed), (0, 2, 37))


def random_jobs():
    rng = Random(2)
    for initial, score in ((INITIAL, watch), ((), identity)):
        for job in range(36):
            k = (0, 1, 2, 7)[job % 4]
            frames = []
            previous = None
            for _ in range(rng.randint(1, 14)):
                edits = tuple((name, rng.choice((0, -1, 2, 7, BIG, -BIG)))
                              for name, _ in initial if rng.randrange(5) == 0)
                size = rng.randint(k, 114)
                choice = rng.randrange(6)
                if previous is not None and choice < 2:
                    items = previous if choice == 0 else previous[::-1]
                elif choice == 2:
                    items = tuple(range(size))
                else:
                    spread = rng.choice((2, 16, 1000))
                    items = tuple(rng.randint(-spread, spread) for _ in range(size))
                frames.append((edits, items))
                previous = items
            check(score, bucket if job % 3 else identity, (initial, tuple(frames)), (k,))


if __name__ == '__main__':
    edges()
    transitions()
    random_jobs()
    print('All direct comparisons passed.')
