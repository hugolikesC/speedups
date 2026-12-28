"""Deterministic direct evaluation, lifetime and admission checks."""

from random import Random

import kernel


def direct(items, state, score, post, k):
    if state is None:
        values = [post(score(x)) for x in items]
    else:
        values = [post(score(x, state.__getitem__)) for x in items]
    if k is None:
        return tuple(values)
    return tuple(sorted(range(len(items)), key=lambda i: (-values[i], i))[:k])


def inspect(stream, state, score, post, cap):
    for bank in (stream, stream._post):
        assert len(bank) <= cap
        assert bank._spill is None
        if bank._cold is not None:
            assert bank._cold <= bank.keys()
        assert 0 <= bank._debt < max(1, cap)
    for raw, result in stream._post.items():
        assert result == post(raw)
    if stream._last is not None:
        saved, reply = stream._last
        assert cap and len(saved) <= cap
        assert set(saved) <= stream.keys()
        assert reply == direct(saved, state, score, post, stream._k)
    assert state == stream._fields
    if state is None or not cap:
        return
    assert not stream._reads
    traces = {}

    def record(name):
        reads.add(name)
        return state[name]

    for key, answer in stream.items():
        reads = set()
        assert post(score(key, record)) == answer
        if reads:
            traces[key] = reads
    assert traces == {x: set(names) for x, names in stream._deps.items()}
    for name in state:
        if stream._scans == 3 or name in stream._index:
            expected = {key for key, names in traces.items() if name in names}
            assert (stream._index.get(name) or set()) == expected


def run(score, post, initial, k, cap, frames, expected=None, observe=None):
    state = None if initial is None else initial.copy()
    original = None if initial is None else initial.copy()
    stream = kernel.make(score, post, initial, k, cap)
    if initial is not None:
        assert stream._fields is not initial
    history = []
    size = 0
    for step, (items, changes) in enumerate(frames):
        old = tuple(list(items)), changes.copy()
        if state is not None:
            state.update(changes)
        want = direct(items, state, score, post, k)
        if expected is not None:
            assert want == expected[step]
        result = stream.apply(items, changes)
        assert type(result) is tuple and all(type(x) is int for x in result)
        assert result == want, (k, cap, step, result, want)
        assert original == initial and old == (items, changes)
        history.append((items, changes, old, result, want))
        inspect(stream, state, score, post, cap)
        if observe is not None:
            observe(step, stream)
        size += len(items)
    for items, changes, old, result, want in history:
        assert (items, changes) == old and result == want
    return size


def identity(x):
    return x


def hand():
    initial = dict(mode=0, bonus=6, fine=-2)

    def score(x, read):
        if x == 0:
            return -20
        name = 'bonus' if x % 2 == read('mode') else 'fine'
        return x + read(name)

    items = (1, 2, 1, 3, 2, 0)
    frames = [(items, edits) for edits in
              ({}, {'mode': 0}, {'mode': 1}, {'bonus': -2}, {'fine': 10})]
    replies = [(-1, 8, -1, 1, 8, -20), (-1, 8, -1, 1, 8, -20),
               (7, 0, 7, 9, 0, -20), (-1, 0, -1, 1, 0, -20),
               (-1, 12, -1, 1, 12, -20)]

    def observe(step, stream):
        assert stream._scans == max(0, step - 1)
        if step < 2:
            assert not stream._index
        if step == 2:
            assert stream._index == {'mode': {1, 2, 3}}

    size = run(score, identity, initial, None, 6, frames, replies, observe)
    size += run(score, identity, initial, 3, 1, frames,
                [(1, 4, 3), (1, 4, 3), (3, 0, 2), (3, 1, 4), (1, 4, 3)])
    return size


def scans():
    cap = 11
    size = 0
    for width in (cap - 1, cap, cap + 1, 2 * cap):
        data = tuple(range(width)) * 18
        frames = [(data[i:i + 5], {}) for i in range(0, len(data), 5)]

        def periodic(step, stream):
            assert set(stream) == set(range(min(cap, width, 5 * (step + 1))))

        size += run(identity, identity, None, None, cap, frames, observe=periodic)

    for first, second in ((10, 10), (11, 11), (12, 12), (1, 35)):
        frames = [(tuple(range(first)), {}),
                  (tuple(range(first, first + second)), {})] * 12

        def alternating(step, stream):
            assert set(stream) == set(range(cap if step else min(cap, first)))

        size += run(identity, identity, None, 1, cap, frames, observe=alternating)

    def post_cycle(step, stream):
        assert set(stream._post) == set(range(cap))

    frames = [(tuple(range(i, i + 12)), {}) for i in range(0, 12 * 18, 12)]
    size += run(lambda x: x % 12, identity, None, 4, cap, frames, observe=post_cycle)

    old, new = tuple(range(cap)), tuple(range(cap, 2 * cap))

    def changed(step, stream):
        expected = old if step < 3 else (() if step == 3 else new)
        assert set(stream) == set(expected)

    frames = [(old, {})] + [(new, {})] * 6
    size += run(identity, identity, None, None, cap, frames, observe=changed)
    return size


BIG = 1 << 170


def watched(x, read):
    if x % 7 == 0:
        return x
    gate = read('mode')
    if (gate + x) % 2:
        bias = read('a')
        return x + bias + (read('rate') if bias % 3 else read('a'))
    if read('b') > 0:
        return (x - read('b')) * read('scale')
    return gate + read('mode') - x


def post(value):
    return -value if abs(value) > 1000 else value % 11 - 7


def randomized(seed):
    rng = Random(seed)
    total = 0
    pool = tuple(range(-10, 11)) + (-BIG, BIG + 1, 0, 0, 1)
    cases = [(None, lambda x: x * 3 + 2), ({}, lambda x, read: x - 1),
             (dict(mode=0, a=-1, b=0, rate=11, scale=-3, unused=0), watched)]
    for initial, score in cases:
        for cap in (0, 1, 7, 35):
            for k in (None, 1, 2, 7):
                frames = []
                state = dict(initial or {})
                for step in range(24):
                    n = (k or 0) if step % 8 == 0 else rng.randrange(k or 0, 24)
                    if step == 3:
                        n = 41
                    items = tuple(rng.choices(pool, k=n))
                    if step % 6 == 4:
                        items = frames[-1][0]
                    if step % 6 == 5:
                        items = frames[-1][0][::-1]
                    changes = {}
                    if state:
                        name = rng.choice(tuple(state))
                        if step % 8 == 1:
                            changes = {name: state[name]}
                        elif step % 8 in (0, 3):
                            changes = {key: rng.choice(pool) for key in state}
                        elif step % 8 in (2, 4, 6):
                            changes = {name: rng.choice(pool)}
                        state.update(changes)
                    frames.append((items, changes))
                total += run(score, post, initial, k, cap, frames)
    return total


if __name__ == "__main__":
    count = hand() + scans() + randomized(1) + randomized(2)
    assert count < 80000
    print("All checks passed for", count, "input positions.")
