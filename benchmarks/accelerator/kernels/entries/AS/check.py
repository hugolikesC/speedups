"""Small deterministic differential checks for the online API."""

from random import Random

import kernel


def _plain(x):
    return x * 3 - 17 if x % 5 else x % 11


def _watch(x, read):
    if x % 7 == 0:
        return x - 11
    if (read("mode") + x) % 3 == 0:
        return read("base") + x + read("base")
    name = "west" if (x + read("side")) % 2 else "east"
    factor = read(name)
    if factor < 0:
        return x % 8 + read("offset")
    return factor * x - read(name)


def _post(x):
    return x % 9 if x % 5 else x // 13


def _reference(score, post, state, items, k):
    if state is None:
        values = [post(score(x)) for x in items]
    else:
        values = [post(score(x, lambda name: state[name])) for x in items]
    if k is None:
        return tuple(values)
    return tuple(sorted(range(len(values)), key=lambda i: (-values[i], i))[:k])


def _bounded(stream, capacity):
    # Count even stale reverse edges and pilot keys against the limit.
    for gate in (stream._source, stream._tail):
        held = set(gate.live)
        if gate.readers is not None:
            for field_keys in gate.readers.values():
                held.update(field_keys)
        assert len(held) <= gate.grants <= capacity
        if gate.pilot is not None:
            held.update(gate.pilot)
        assert len(held) <= capacity
    if stream._ordered is not None:
        assert len(stream._ordered) <= capacity and len(stream._answer) <= capacity
        assert all(x in stream._source.live for x in stream._ordered)
    else:
        assert stream._answer is None


def _exercise(score, post, initial, k, capacity, frames, expected=None):
    state = None if initial is None else dict(initial)
    supplied = None if initial is None else dict(initial)
    stream = kernel.make(score, post, supplied, k, capacity)
    assert state == supplied
    if supplied is not None:
        supplied.clear()  # the instance must own a copy
    old = []
    work = 0
    for number, (items, changes) in enumerate(frames):
        work += len(items)
        if state is not None:
            state.update(changes)
        before = list(items), changes.copy()
        direct = _reference(score, post, state, items, k)
        if expected is not None:
            assert direct == expected[number]
        actual = stream.apply(items, changes)
        assert type(actual) is tuple and all(type(v) is int for v in actual)
        assert actual == direct, (number, k, capacity, actual, direct)
        assert (list(items), changes) == before
        old.append((actual, direct))
        _bounded(stream, capacity)
    assert all(got == want for got, want in old)
    return work


def _hand():
    def choose(x, read):
        if x < 0:
            return x
        if not x:
            return read("base") + read("base")
        return read("right") if read("side") else read("left")

    fields = {"side": 0, "left": 10, "right": 10, "base": 3}
    items = (0, 1, 1, -1, 0, 2, 1, 0, 2, 1, 1, 0)
    # The selector changes without changing the answer. A later edit must
    # depend on the new branch. Two distinct positions have the same key.
    updates = ({}, {"side": 1}, {"left": 100}, {"right": 3},
               {"base": 1}, {"left": 8, "side": 0}, {"side": 0})
    ranks = ((1, 2, 5), (1, 2, 5), (1, 2, 5), (0, 4, 7),
             (0, 1, 2), (1, 2, 5), (1, 2, 5))
    frames = tuple((items, edit) for edit in updates)
    work = _exercise(choose, lambda x: x // 2, fields, 3, 4, frames, ranks)
    work += _exercise(choose, lambda x: x // 2, fields, 3, 12, frames, ranks)
    work += _exercise(choose, lambda x: x // 2, fields, None, 4,
                      ((items, {}), ((), {"base": 12}), ((0, 0), {})),
                      ((3, 5, 5, -1, 3, 5, 5, 3, 5, 5, 5, 3), (), (12, 12)))
    work += _exercise(lambda x: -x, abs, None, 5, 1,
                      (((2, -2, 0, 3, -3), {}),), ((3, 4, 0, 1, 2),))
    return work


def _random_frames(rng, initial, k):
    state = dict(initial or {})
    names = tuple(state)
    sizes = (0, 1, 7, 8, 23, 24, 25, 45, 45, 45, 64, 64, 64,
             80, 80, 80, 96, 96, 96, 128)
    for frame, size in enumerate(sizes):
        n = max(size, k or 0)
        if frame in (1, 3, 12):
            items = [rng.randrange(-3, 4)] * n
        elif 7 <= frame < 10:
            items = list(range(-20, n - 20))
            if frame == 9:
                rng.shuffle(items)
        elif 13 <= frame < 16:
            items = [rng.randrange(-10 ** 50, 10 ** 50) for _ in range(n)]
        else:
            radius = rng.choice((2, 4, 15, 40))
            items = [rng.randint(-radius, radius) for _ in range(n)]
            if n >= 8:
                items[0] = -(1 << 230)
                items[-1] = 1 << 190
        edit = {}
        if names:
            if frame % 6 == 0:
                edit = {name: rng.randint(-5, 5) for name in names}
            elif frame % 6 == 1:
                name = rng.choice(names)
                edit[name] = state[name]
            elif frame % 6 in (2, 4, 5):
                edit[rng.choice(names)] = rng.choice((0, -1, 2, -(1 << 144), 1 << 152))
            state.update(edit)
        yield tuple(items), edit


def main():
    work = _hand()
    fields = {"mode": 1, "side": 0, "base": 2, "west": -4, "east": 3,
              "offset": 8, "unread": 99}
    for seed in (1, 2):
        rng = Random(seed)
        for score, initial in ((_plain, None), (_watch, fields)):
            for k in (None, 1, 7):
                for cap in (0, 1, 5, 32, 256):
                    frames = _random_frames(rng, initial, k)
                    work += _exercise(score, _post, initial, k, cap, frames)

    # Distinct inputs, repeated post inputs, and empty watched fields.
    pages = tuple((tuple(range(90 * i, 90 * i + 90)), {}) for i in range(12))
    work += _exercise(lambda x, read: x % 4, _post, {}, None, 4, pages)
    work += _exercise(lambda x: x % 4, _post, None, 2, 10 ** 60, pages)

    # Warm a cache, reorder hits, force one late miss and change the footprint.
    keys = tuple(range(64))
    warm = ((keys, {}), (keys, {}), (keys[::-1], {}), (keys, {}),
            (keys[:-1] + (1000,), {}), (keys[:32] * 2, {"mode": -2}),
            (keys, {"base": 4}), ((), {"west": 42}), (keys, {}))
    work += _exercise(_watch, _post, fields, None, 64, warm)
    # A fixed order can reuse the final reply. Invalidation on an empty
    # frame must already have taken effect when that order returns.
    same = tuple(range(12)) * 4
    replay = ((same, {}), (same, {"unread": 88}), ((), {"base": -28}),
              (same, {}), (same[::-1], {}), (same[::-1], {"mode": 7}),
              (same, {"side": -7}), (same, {}), (same, {"offset": 3}))
    work += _exercise(_watch, _post, fields, None, 48, replay)
    assert 0 < work < 80000


if __name__ == "__main__":
    main()
