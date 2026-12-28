"""Independent online checks. A successful run is silent."""

from random import Random

import kernel


def _direct(score, post, fields, items, k):
    if fields is None:
        answers = tuple(post(score(x)) for x in items)
    else:
        answers = tuple(post(score(x, fields.__getitem__)) for x in items)
    if k is None:
        return answers
    return tuple(sorted(range(len(items)), key=lambda p: (-answers[p], p))[:k])


def _storage(stream, cap, fields, score, post):
    assert len(stream._values) <= cap
    assert stream._project._memo.cache_info().currsize <= cap
    if stream._last is not None:
        assert 0 < cap and len(stream._last) <= cap
        assert all(key in stream._values for key in stream._last)
        if stream._members is not None:
            assert stream._members == frozenset(stream._last)
    else:
        assert stream._reply is None and stream._members is None
    assert fields == stream._fields
    if fields is None:
        assert not stream._users and not stream._deps
        return

    # Reconstruct the active edges independently, even after a branch
    # redirects a key to a field used by a different set of keys.
    inverse = {}
    traces = {}

    def read(field):
        trace.add(field)
        return fields[field]

    for key, value in stream._values.items():
        trace = set()
        assert post(score(key, read)) == value
        if trace:
            traces[key] = trace
            for field in trace:
                inverse.setdefault(field, set()).add(key)
    assert inverse == stream._users
    assert traces == {key: set(names) for key, names in stream._deps.items()}
    assert all(len(names) == len(set(names)) for names in stream._deps.values())


def _compare(score, post, initial, k, cap, frames, expected=None):
    fields = None if initial is None else initial.copy()
    initial_copy = None if initial is None else initial.copy()
    stream = kernel.make(score, post, initial, k, cap)
    saved = []
    for index, (items, edits) in enumerate(frames):
        before = edits.copy()
        original = tuple(list(items))
        if fields is not None:
            fields.update(edits)
        want = _direct(score, post, fields, items, k)
        if expected is not None:
            assert want == expected[index]
        got = stream.apply(items, edits)
        assert edits == before and items == original and initial == initial_copy
        assert type(got) is tuple and got == want
        assert all(type(x) is int for x in got)
        saved.append((got, want))
        _storage(stream, cap, fields, score, post)
    assert all(got == want for got, want in saved)
    return stream


def _hand():
    def score(x, read):
        if x < 0:
            return 1
        name = ("left", "right")[(x & 1) ^ read("route")]
        return read(name) + read(name) + x % 3

    def post(value):
        return value // 3

    items = (0, 1, 2, 3, 0, -1)
    initial = {"route": 0, "left": 5, "right": 2, "unused": 9}
    frames = [(items, {}), (items, {"left": 5, "unused": -2}),
              (items, {"route": 1}), (items, {"left": -2})]
    ordered = ((3, 1, 4, 1, 3, 0), (3, 1, 4, 1, 3, 0),
               (1, 3, 2, 3, 1, 0), (1, -1, 2, -2, 1, 0))
    ranked = ((2, 0, 4, 1), (2, 0, 4, 1), (1, 3, 2, 0), (2, 0, 4, 5))
    for cap in (0, 1, 5, 6):
        _compare(score, post, initial, None, cap, frames, ordered)
        _compare(score, post, initial, 4, cap, frames, ranked)

    # A routing edit changes the raw score from 10 to 9, preserving
    # band 3 but moving the dependency from left to right.
    def routed(x, read):
        if x == 0:
            return 8
        return read("right" if read("route") else "left")

    route = {"route": 0, "left": 10, "right": 9}
    rows = (0, 3, 3, 0)
    edits = [(rows, {}), (rows, {"route": 1}), (rows, {"left": -8}),
             (rows, {"right": -7})]
    _compare(routed, post, route, 2, 4, edits,
             ((1, 2), (1, 2), (1, 2), (0, 3)))

    # A caller's later edit to its starting dictionary is not a replacement.
    isolated = kernel.make(score, post, initial, None, 6)
    initial["left"] = 200
    assert isolated.apply(items, {}) == ordered[0]


def _plain(x):
    return x if x % 7 else x % 5


def _silent(x, read):
    return (x % 5) - 3


def _watched(x, read):
    if not x % 7:
        return x
    route = "a" if x & 1 else "b"
    choice = (x + read(route)) % 3
    field = ("red", "blue", "green")[choice]
    value = read(field) + read(field)
    if value < read(route):
        return value - read("bias") + x % 4
    return value + x % 4


def _post(value):
    return value // 7 if abs(value) > 200 else (value % 13) - 8


def _frames(rng, initial, k):
    pool = list(range(-14, 15)) + [-(1 << 157), 1 << 179, (1 << 261) + 1]
    data = []
    fields = initial.copy() if initial else {}
    for step in range(19):
        edits = {}
        if fields:
            if step % 5 == 0:
                edits = {name: rng.choice(pool) for name in fields}
            elif step % 5 == 1:
                edits = {"unused": rng.choice(pool), "a": fields["a"]}
            elif step % 5 == 2:
                edits = {"b": fields["b"] + 1}
            elif step % 5 == 3:
                edits = {rng.choice(tuple(fields)): rng.choice(pool)}
            fields.update(edits)
        if step % 5 == 1:
            items = data[-1][0]
        elif step % 5 == 2:
            items = tuple(reversed(data[-1][0]))
        elif step % 5 == 3:
            items = (rng.choice(pool),) * (k or 0)
        else:
            items = tuple(rng.choices(pool, k=rng.randint(k or 0, 37)))
        data.append((items, edits))
    return data


def _phases():
    # Four cold probe windows with gaps of 49, 113, 241 and 241.
    start = 65 + 129 + 257 + 257
    stop = start + 16 + 32 + 64 + 128 + 256 + 256

    def score(x):
        return -999 if start <= x < stop else x

    bounds = (0, 2, 20, 33, 68, 192, 193, 220, 444, start)
    cold = [(tuple(range(a, b)), {}) for a, b in zip(bounds, bounds[1:])]
    hot = [(tuple(range(start, start + 41)), {}), (tuple(range(start + 41, stop)), {})]
    tail = [(tuple(range(stop, stop + 256 + 49 + 16 + 113)), {})]
    for frames, misses, hits in ((cold, 64, 0), (cold + hot, 65, 751),
                                 (cold + hot + tail, 65 + 272, 751)):
        stream = _compare(score, _post, None, 2, 16, frames)
        info = stream._project._memo.cache_info()
        assert (info.misses, info.hits) == (misses, hits)

    # Small k with many ties and negative values takes the heap path.
    tied = [((3, -3, 7, 2, 5, 3) * 48, {}), ((1,) * 216, {})]
    _compare(_silent, _post, {}, 5, 1, tied)
    _compare(_silent, _post, {}, 5, 0, tied)


def main():
    _hand()
    _phases()
    initial = dict(a=0, b=1, bias=-9, red=3, blue=-1, green=4, unused=12)
    n = 0
    for seed in (1, 2):
        rng = Random(seed)
        for score, fields in ((_plain, None), (_silent, {}), (_watched, initial)):
            for k in (None, 1, 5):
                for capacity in (0, 1, 7, 29, 1 << 90):
                    frames = _frames(rng, fields, k)
                    _compare(score, _post, fields, k, capacity, frames)
                    n += sum(len(items) for items, _ in frames)
    assert n < 50000


if __name__ == "__main__":
    main()
