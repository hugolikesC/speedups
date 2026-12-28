"""Standalone comparison with a fresh score and post at every position."""

from random import Random

from candidate import run


_HUGE = 1 << 217


def _direct(score, post, k, payload):
    initial, frames = payload
    state = dict(initial)
    result = []
    for changes, items in frames:
        state.update(changes)
        values = []
        for x in items:
            raw = score(x, state.__getitem__) if initial else score(x)
            values.append(post(raw))
        if k:
            order = sorted(range(len(items)), key=lambda i: (-values[i], i))
            result.append(tuple(order[:k]))
        else:
            result.append(tuple(values))
    return tuple(result)


def _check(score, post, payload, ks, hand=None):
    snapshot = repr(payload)
    saved = []
    for k in ks:
        expected = _direct(score, post, k, payload)
        if hand is not None:
            assert expected == hand[k]
        answer = run(score, post, k, payload)
        assert type(answer) is tuple and len(answer) == len(payload[1])
        for row, target in zip(answer, expected):
            assert type(row) is tuple and all(type(x) is int for x in row)
            assert row == target, (k, row[:12], target[:12])
        assert repr(payload) == snapshot
        saved.append((answer, expected))
    assert all(actual == expected for actual, expected in saved)
    return len(ks) * sum(len(items) for _, items in payload[1])


def _watch(x, read):
    if x % 5 == 0:
        return -x
    field = "left" if read("switch") == 0 else "right"
    level = read(field)
    if level < 0:
        return x + read("adjust") - read(field)
    return x + level + read(field)


def _sparse(x):
    if x in (0, 37, 405):
        return _HUGE
    if x in (6, 38, 480):
        return -_HUGE
    return -9


def _edges():
    def identity(x):
        return x

    initial = (("switch", 0), ("left", 8), ("right", 8), ("adjust", -9))
    total = _check(identity, identity, ((), ()), (0, 1))
    total += _check(_watch, identity, (initial, ()), (0, 3))
    total += _check(identity, identity, ((), (((), (4, 7, 4)),)), (0, 2),
                    {0: ((4, 7, 4),), 2: ((1, 0),)})
    total += _check(_watch, identity, (initial, (((), (-_HUGE,)),)), (0, 1))
    empty = (((), ()), ((("switch", 1),), ()), ((), (7,)), ((("right", -8),), ()),
             ((), (7,)), ((), ()), ((), ()))
    total += _check(_watch, identity, (initial, empty), (0,))

    # Equal branch results hide a change of dependencies. Stale reads of the
    # old field should never allow a hit after the new field changes.
    data = (3,) * 63 + (10,) * 44 + (3,) * 90 + (-7,) * 64
    updates = ((), (("switch", 1),), (("left", -2),), (("right", -3),),
               (("adjust", _HUGE),), (("adjust", _HUGE),), (),
               (("switch", 0), ("left", 20), ("right", 9), ("adjust", 5)))
    frames = tuple((edits, data) for edits in updates)
    total += _check(_watch, lambda x: x // 4, (initial, frames), (0, 1, 70, len(data)))

    # Disjoint key runs with equal final scores. Include a cutoff inside a run.
    tied = (6,) * 80 + (4,) * 30 + (7,) * 80 + (9,) * 18 + (6,) * 22
    total += _check(identity, lambda x: x // 2, ((), (((), tied),)), (0, 1, 150, 230))
    unique = tuple(range(512))
    total += _check(identity, _sparse, ((), (((), unique),)), (0, 1, 2, 256, 511, 512))
    total += _check(identity, lambda x: 0, ((), (((), unique),)), (0, 200))
    # Repeated, interleaved maxima and a single maximum. Deliberately make
    # two short equal stretches inside an otherwise distinct sequence.
    misleading = list(unique)
    for p in (170, 340):
        misleading[p:p + 3] = [-_HUGE] * 3
    alternating = (7, -2, 7, -_HUGE, -1, 0, 4, 0) * 64
    flat = (_HUGE,) * 512
    frames = tuple(((), row) for row in (alternating, unique, tuple(misleading), flat, flat))
    total += _check(identity, identity, ((), frames), (0, 1, 8, 13, 512))
    return total


def _random(rng, watched):
    initial = (("switch", 0), ("left", -6), ("right", 4), ("adjust", _HUGE)) if watched else ()
    state = dict(initial)
    pool = (-_HUGE, -_HUGE + 1, -2, -1, 0, 1, 2, 3, _HUGE)
    frames = []
    for step in range(8):
        edits = ()
        if watched:
            names = rng.sample(tuple(state), rng.randrange(5))
            edits = tuple((name, rng.choice((state[name], rng.choice(pool)))) for name in names)
            state.update(edits)
        n = rng.choice((1, 2, 27, 31, 32, 33, 83, 128, 191))
        if step == 0:
            items = tuple(rng.choice(pool) for _ in range(128))
        elif step in (1, 4, 6):
            items = frames[-1][1]
        elif step == 3:
            items = (rng.choice(pool),) * n + (rng.choice(pool),) * n
        elif step == 5:
            items = tuple(rng.randrange(-100, 100) for _ in range(n))
        else:
            items = tuple(rng.choice(pool) for _ in range(n))
        frames.append((edits, items))
    minimum = min(len(row) for _, row in frames)
    ks = tuple(dict.fromkeys((0, 1, rng.randint(1, minimum), minimum)))
    return _check(_watch if watched else lambda x: 3 * x - 4, lambda x: x // 3,
                  (initial, tuple(frames)), ks)


if __name__ == "__main__":
    count = _edges()
    for seed in (1, 2):
        rng = Random(seed)
        for watched in (False, True):
            for _ in range(4):
                count += _random(rng, watched)
    print("PASS", count, "input positions with independent full recomputation")
