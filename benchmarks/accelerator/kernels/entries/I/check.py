"""Silent differential checks for kernel.make."""
from random import Random

from kernel import _probe, make


def _storage(engine, capacity):
    keys = set(engine.cache).union(engine.trial)
    if engine.last is not None:
        items, reply, members = engine.last
        assert len(items) <= capacity and len(reply) <= capacity
        keys.update(items)
        if members is not None:
            assert set(members) == set(items) <= engine.cache.keys()
    assert len(keys) <= capacity
    projected = set(engine.project).union(engine.project.trial)
    if engine.project.saved is not None:
        raw, outputs = engine.project.saved
        assert len(raw) == len(outputs) <= capacity
        assert engine.project.trial.keys() <= set(raw)
        assert all(raw[i] == x for x, i in engine.project.trial.items())
        projected.update(raw)
    assert len(projected) <= capacity
    for key, names in engine.dependencies.items():
        assert key in engine.cache
        assert all(key in engine.readers[name] for name in names)
    for name, readers in engine.readers.items():
        assert readers and all(name in engine.dependencies[x] for x in readers)
    if not capacity:
        assert not keys and engine.last is None
        assert not engine.project and not engine.project.trial


def _replay(score, post, initial, k, capacity, frames, manual=None):
    fields = None if initial is None else initial.copy()
    snapshot = None if initial is None else tuple(initial.items())
    engine = make(score, post, initial, k, capacity)
    held = []
    count = 0
    for i, (items, changes) in enumerate(frames):
        input_copy = list(items), tuple(changes.items())
        if fields is None:
            values = tuple(post(score(x)) for x in items)
        else:
            fields.update(changes)
            values = tuple(post(score(x, fields.__getitem__)) for x in items)
        if k is None:
            expected = values
        else:
            order = sorted(range(len(items)), key=lambda p: (-values[p], p))
            expected = tuple(order[:k])
        if manual is not None:
            assert expected == manual[i]
        reply = engine.apply(items, changes)
        assert type(reply) is tuple and all(type(x) is int for x in reply)
        assert reply == expected, (i, capacity, k)
        assert input_copy == (list(items), tuple(changes.items()))
        assert initial is None or tuple(initial.items()) == snapshot
        held.append((reply, expected, changes, input_copy[1]))
        count += len(items)
        _storage(engine, capacity)
    for reply, expected, changes, original in held:
        assert reply == expected and tuple(changes.items()) == original
    return count


def _switch(x, read):
    if x < 0:
        return -5
    return x + read("east" if read("which") else "west")


def _hand():
    initial = {"which": 0, "west": 6, "east": 6}
    items = (0, 2, 1, 2, -1)
    frames = ((items, {}), (items, {"which": 1}), (items, {"west": 12}),
              (items, {"east": -8}), ((2, -1, 1, 0, 2), {}))
    # The branch changes while the score stays equal, then only the new read matters.
    answers = ((3, 4, 3, 4, -3),) * 3 + ((-4, -3, -4, -3, -3), (-3, -3, -4, -4, -3))
    ranks = ((1, 3, 0),) * 3 + ((1, 3, 4), (0, 1, 4))
    count = 0
    for cap in (0, 1, 5, 2**80):
        for k, expected in ((None, answers), (3, ranks)):
            count += _replay(_switch, lambda x: x // 2, initial, k, cap, frames, expected)
    left = make(_switch, abs, initial, None, 1)
    right = make(_switch, abs, initial, None, 1)
    initial["west"] = 42
    assert left.apply((1,), {"west": 3}) == (4,)
    assert right.apply((1,), {}) == (7,)
    assert left.apply((1,), {}) == (4,)
    return count + 3


def _watched(x, read):
    if x % 7 == 0:
        return x // 13
    which = read("gate")
    name = "abcd"[(x + which) % 4]
    base = read(name)
    if base & 1:
        return x + base * read("scale") + read(name)
    return (x % 9) - read("bias") + read("gate")


def _plain(x):
    return x * 11 - 4 if x >= 0 else (-x) % 11 - 5


def _post(x):
    return -(x // 3) if x % 3 == 0 else x % 5 - 2


def _mixed(rng, initial, k):
    fields = None if initial is None else initial.copy()
    previous = ()
    sizes = (0, 1, 8, 12, 13, 30, 64, 65, 73, 14, 11, 44, 7, 7, 7, 100, 19, 0)
    for t, size in enumerate(sizes):
        n = max(size, k or 0)
        changes = {}
        if fields:
            if t % 4 == 1:
                changes = {name: rng.randrange(-9, 10) for name in fields}
            elif t % 4 == 2:
                name = rng.choice(tuple(fields))
                changes = {name: fields[name]}
            elif t % 4 == 3:
                changes = {rng.choice(tuple(fields)): 2**155 + rng.randrange(10)}
            fields.update(changes)
        if t == 13:
            items = tuple(reversed(previous))
        elif t == 14:
            items = previous
        elif t % 3 == 0:
            items = tuple(rng.sample(range(-130, 130), n))
        else:
            choices = (-2**203, -9, -1, 0, 1, 2, 4, 7, 2**168, rng.randrange(-50, 50))
            items = tuple(rng.choice(choices) for _ in range(n))
        previous = items
        yield items, changes


def _alternating():
    many = tuple(range(4097))
    mixed = tuple(-1 - i for i in many)
    tiny = (-8, -8, 0, 0, 7)
    frames = ((tiny, {}), (many, {}), (tiny, {}), (mixed, {}),
              (tiny, {}), (many[::-1], {}), (tiny, {}), (mixed[::-1], {}))
    checked = _replay(_plain, _post, None, None, 64, frames)

    def changing(x, read):
        return x % 13 if read("group") else x + read("offset")

    watched = ((many, {}), (tiny, {}), (many, {"group": 1}), (tiny, {"offset": 99}),
               (many, {"group": 0}), (tiny, {}), (many[::-1], {"offset": 99}))
    checked += _replay(changing, _post, {"group": 0, "offset": -7}, 5, 8192, watched)
    checked += _replay(_plain, _post, None, 1, 0, ((mixed, {}),))
    return checked


def _cross_inputs():
    # Fresh source keys produce the same mostly distinct post inputs.
    n = 257
    turns = (0, 0, 43, 85, 0, 7, 111)
    frames = [(tuple(t * n + (i + shift) % n for i in range(n)), {})
              for t, shift in enumerate(turns)]
    total = 0
    for cap, k in ((0, None), (1, 3), (n, n), (2 * n, None)):
        total += _replay(lambda x: x % n - 131, _post, None, k, cap, frames)

    # A switch changes every raw score, leaves all final scores equal,
    # and moves a dependency to a previously unread field.
    def switch(x, read):
        return x * 10 + read("b" if read("mode") else "a")

    items = tuple(i % 17 for i in range(96))
    changes = ({}, {"mode": 1}, {"a": 100}, {"b": -15},
               {"b": 17}, {"mode": 0}, {"a": -99}, {"b": 20})
    total += _replay(switch, lambda v: v // 10, {"mode": 0, "a": 2, "b": 3},
                     4, 128, ((items, c) for c in changes))
    return total


def _alignment():
    # New keys on every frame, with every nonzero rotation of a distinct vector.
    n = 67
    post = lambda x: 1 - 5 * x
    stream = make(lambda x: x % 1000, post, None, None, n)
    raw = tuple(range(n))
    count = 0
    for shift in range(n):
        raw = raw[shift:] + raw[:shift]
        if shift:
            assert len(stream.project.trial.keys() & set(_probe(raw))) >= 2
        items = tuple(1000 * shift + x for x in raw)
        expected = tuple(map(post, raw))
        assert stream.apply(items, {}) == expected
        assert stream.project.saved == (raw, expected) and not stream.project
        _storage(stream, n)
        count += n
        if shift == 11:
            assert stream.apply((-998, -321, -998), {}) == (post(2), post(679), post(2))
            _storage(stream, n)
            count += 3
    # Slide in either direction. A last, unsampled change defeats a false match.
    shifted = list(range(1, n)) + [0]
    shifted[27] = 913
    assert 913 not in _probe(tuple(shifted))
    for t, row in enumerate((range(1, n + 1), range(3, n + 3), range(n), shifted), n):
        items = tuple(1000 * t + x for x in row)
        assert stream.apply(items, {}) == tuple(map(post, row))
        _storage(stream, n)
        count += n
    return count


def main():
    if not __debug__:
        raise SystemExit("Run with assertions enabled")
    count = _hand() + _alternating() + _cross_inputs() + _alignment()
    settings = {"gate": 0, "a": 2, "b": -3, "c": 4, "d": 5, "bias": 1, "scale": -8}
    for seed in (1, 2):
        rng = Random(seed)
        for score, initial in ((_plain, None), (_watched, settings)):
            for k in (None, 1, 5):
                for cap in (0, 1, 7, 64, 256):
                    count += _replay(score, _post, initial, k, cap, _mixed(rng, initial, k))
    count += _replay(lambda x, read: x, _post, {}, None, 1, (((), {}), ((3, -1, 3), {})))
    assert count < 80_000
    return count


if __name__ == "__main__":
    main()
