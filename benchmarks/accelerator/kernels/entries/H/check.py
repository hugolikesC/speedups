"""Small, deterministic differential and invariant checks."""

from random import Random

import kernel


LARGE = 1 << 277
SPECIAL = (0, 1, -1, -2, LARGE, -LARGE, (1 << 61) - 1, -((1 << 61) - 1))
FIELDS = {"gate": 0, "left": -3, "right": 9, "drift": 2, "bias": 0, "idle": 0}


def plain(x):
    return (x * x + x) % 23 - 11


def watched(x, read):
    if x % 7 == 0:
        return -x
    gate = read("gate")
    value = read("left") if (gate + x) & 1 else read("right")
    if (value ^ x) & 2:
        value += read("drift")
    return x + value + read("gate") - gate + read("bias")


def post(x):
    return x % 11 - 5 if x % 4 else -x


def identity(x):
    return x


def direct(items, fields, score, finish, k):
    if fields is None:
        values = [finish(score(x)) for x in items]
    else:
        def lookup(field_name):
            return fields[field_name]
        values = [finish(score(x, lookup)) for x in items]
    if k is None:
        return tuple(values)
    return tuple(sorted(range(len(values)), key=lambda p: (-values[p], p))[:k])


def invariants(stream, cap):
    cache = stream.values
    assert len(cache) <= cap and len(stream.posts) <= cap
    assert stream.invalid <= cache.keys() and stream.reads.keys() <= cache.keys()
    assert all(names and all(x in stream.users[f] for f in names)
               for x, names in stream.reads.items())
    assert all(users and all(f in stream.reads[x] for x in users)
               for f, users in stream.users.items())
    view = stream.layout
    if view is None:
        assert not stream.pending
        return
    assert len(view.items) <= cap
    assert stream.pending <= view.pos.keys() <= cache.keys()
    oracle = {}
    for p, x in enumerate(view.items):
        oracle.setdefault(x, []).append(p)
    assert oracle.keys() == view.pos.keys()
    for x, row in view.pos.items():
        if row is None:
            assert not view.indexed
        else:
            wanted = oracle[x][:view.prefix] if view.prefix else oracle[x]
            assert ([row] if isinstance(row, int) else row) == wanted
    if view.buffer is not None:
        assert tuple(view.buffer) == view.reply
    if view.front is not None and not stream.pending:
        pairs = {x: (-cache[x], row[0]) for x, row in oracle.items()}
        assert len(view.front) >= min(len(pairs), stream.k)
        for x, pair in pairs.items():
            if x in view.front:
                assert view.front[x] == pair
                assert view.bound is None or pair <= view.bound
            else:
                assert view.bound is not None and pair > view.bound


def compare(score, finish, initial, k, cap, frames):
    fields = None if initial is None else initial.copy()
    supplied = None if initial is None else initial.copy()
    stream = kernel.make(score, finish, supplied, k, cap)
    assert supplied == fields
    if supplied is not None:
        supplied.clear()  # Future reads must use a private copy.
    saved = []
    changes = {}
    count = 0
    for number, (items, edit) in enumerate(frames):
        assert k is None or k <= len(items)
        original = tuple(list(items))
        changes.clear()
        changes.update(edit)
        if fields is not None:
            fields.update(edit)
        expected = direct(original, fields, score, finish, k)
        got = stream.apply(items, changes)
        assert type(got) is tuple and all(type(v) is int for v in got)
        assert got == expected, (number, k, cap, got, expected)
        assert items == original and changes == edit and not supplied
        saved.append((got, expected))
        count += len(items)
        invariants(stream, cap)
    assert all(got == expected for got, expected in saved)
    return count


def hand():
    def pick(x, read):
        return read("left") if read("gate") == x else read("right")

    seq = (2, 2, 0, 1, 2)
    fields = {"left": 8, "right": -4, "gate": 2}
    rank = kernel.make(pick, identity, fields, 3, 5)
    first = rank.apply(seq, {})
    assert first == (0, 1, 4)
    assert rank.apply(seq, {"gate": 0}) == (2, 0, 1)
    assert rank.apply(seq, {"right": 8}) == (0, 1, 2)
    assert first == (0, 1, 4)
    ordered = kernel.make(pick, identity, fields, None, 5)
    assert ordered.apply(seq, {}) == (8, 8, -4, -4, 8)
    assert ordered.apply((), {"gate": 0}) == ()
    assert ordered.apply(seq, {"left": 0}) == (-4, -4, 0, -4, -4)
    empty = [((), {}), (SPECIAL, {}), ((-1, 0, -1), {})]
    return 25 + compare(lambda x, read: x, post, {}, None, 1, empty)


def sparse_example():
    fields = {str(i): i for i in range(32)}
    items = tuple(range(32)) * 4
    stream = kernel.make(lambda x, read: read(str(x)), identity, fields, None, 128)
    first = stream.apply(items, {})
    old_reads = stream.reads.copy()
    reply = stream.apply(items, {"7": -1})
    assert first == items and reply == tuple(-1 if x == 7 else x for x in items)
    assert stream.layout.pos[7] == [7, 39, 71, 103]
    assert {x for x in old_reads if old_reads[x] is not stream.reads[x]} == {7}
    assert stream.apply(items, {"7": -1}) is reply
    invariants(stream, 128)
    return len(items) * 3


def alternating():
    stream = kernel.make(identity, post, None, None, 16)
    small = (-1, -2)
    scan = tuple(range(80))
    groups = (90, 91, 92) * 24
    frames = (small, scan, groups, small, scan, groups)
    for i, frame in enumerate(frames):
        assert stream.apply(frame, {}) == tuple(map(post, frame))
        assert stream.layout.items == small
        if i >= 2:
            assert {90, 91, 92} <= stream.values.keys()
        invariants(stream, 16)
    return sum(map(len, frames))


def repeated(rng, k):
    # Successive demotions exhaust the reserve. Repeated winners straddle ties.
    items = tuple(range(41)) + tuple(rng.randrange(41) for _ in range(60))
    yield items, {}
    yield tuple(list(items)), {"0": 100}
    for i in range(18):
        yield items, {str(i): -100 - i}
    small = max(1, k or 0)
    yield (18,) * small, {"18": 1000}
    yield (18, 19) * 76, {"19": 1000}
    yield items, {}
    yield items, {str(i): 0 for i in range(41)}
    for j in range(14):
        row = list(items)
        for i in rng.sample(range(len(row)), 1 + j % 2):
            row[i] = rng.randrange(50)
        if j % 4 == 0:
            row.append(rng.randrange(50))
        elif j % 4 == 3:
            row.pop()
        items = tuple(row)
        yield items, {str(rng.randrange(41)): rng.choice((-1, 0, 1))}
    yield items[1:] + items[:1], {"0": LARGE}


def prefixes(d):
    items = tuple(i % d for i in range(180))
    yield items, {}
    yield items, {"0": 400}
    # Remove the winning key's head, exposing a previously hidden occurrence.
    row = list(items)
    row[0] = 1
    items = tuple(row)
    yield items, {}
    yield items, {"1": 400}
    yield (0, 0, 1), {"0": 0}
    yield items, {"1": 0}
    yield items + (49,), {"49": 400}
    row[0:4] = [31, 32, 33, 34]
    yield tuple(row) + (49,), {"32": 400}
    yield tuple(row), {"0": LARGE}


def random_frames(rng, is_watched, k):
    minimum = k or 0
    last = ()
    for i in range(32):
        kind = i % 8
        if kind == 0:
            n = rng.randint(minimum, 42)
            items = tuple(rng.choice(SPECIAL) for _ in range(n))
        elif kind == 1:
            items = last
        elif kind == 2:
            items = tuple(reversed(last))
        elif kind == 3:
            items = tuple(rng.sample(range(-100, 100), rng.randint(minimum, 48)))
        elif kind == 4:
            items = (rng.choice(SPECIAL),) * rng.randint(minimum, 40)
        elif kind == 5:
            items = tuple(list(last))
        elif kind == 6:
            items = tuple(range(minimum))
        else:
            items = tuple(rng.randrange(-5, 6) for _ in range(minimum + 18))
        edit = {}
        if is_watched:
            if i % 5 == 0:
                edit = {name: rng.choice(SPECIAL) for name in FIELDS}
            elif i % 5 == 1:
                edit = {"idle": 0}
            elif i % 5 == 2:
                edit = {"gate": i % 3, "left": rng.randrange(-9, 9)}
            elif i % 5 == 3:
                edit = {"bias": rng.choice(SPECIAL)}
        yield items, edit
        last = items


def main():
    count = hand() + sparse_example() + alternating()
    # The top score may run out before k, even when most keys repeat.
    rare = (9, 8) + (0, 1, 2, 3) * 12
    for cap in (0, 4, 50):
        count += compare(identity, identity, None, 5, cap, [(rare, {})])
        count += compare(identity, lambda x: int(x > 7), None, 5, cap,
                         [(rare, {}), (rare[::-1], {})])
    rng = Random(234701)
    for initial, score in ((None, plain), (FIELDS, watched)):
        for k in (None, 1, 3, 11):
            for cap in (0, 1, 7, 30, 96):
                count += compare(score, post, initial, k, cap,
                                 random_frames(rng, initial is not None, k))
    fields = {str(i): 100 - i for i in range(50)}
    for k in (None, 1, 3, 10, 22, 31):
        count += compare(lambda x, read: read(str(x)), identity, fields, k, 104,
                         repeated(rng, k))
    for d in (3, 9):
        for k in (None, 1, 3):
            count += compare(lambda x, read: read(field_name=str(x)), identity,
                             fields, k, 182, prefixes(d))
    # Alternate a cacheable large layout with tiny and oversized batches.
    large = tuple(range(-80, 80))
    heavy = (0, 9, 9, -8, 3) * 53
    frames = [(large, {}), (heavy, {"gate": 1}), (large, {}),
              ((9, 9, 9), {"right": LARGE}), (large, {"drift": 1}),
              (heavy, {"bias": 10}), (large, {}), (large, {"bias": 10})]
    for k in (None, 1, 3):
        for cap in (0, 4, 160):
            count += compare(watched, post, FIELDS, k, cap, frames)
    count += compare(lambda x, read: read(field_name="value"), identity,
                     {"value": -LARGE}, None, 0,
                     [((0, 1, -1, 1), {}), ((0, 0), {"value": 0})])
    assert count < 80000, count
    return count


if __name__ == "__main__":
    main()
