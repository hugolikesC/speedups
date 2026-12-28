"""Small deterministic differential tests for all four modes."""

from random import Random

import kernel


def direct(score, post, fields, k, items):
    if fields is None:
        result = tuple(post(score(x)) for x in items)
    else:
        result = tuple(post(score(x, fields.__getitem__)) for x in items)
    if k is None:
        return result
    return tuple(sorted(range(len(items)), key=lambda j: (-result[j], j))[:k])


def exact(actual, expected):
    assert type(actual) is tuple and all(type(x) is int for x in actual)
    assert actual == expected, (actual, expected)


def invariant(engine, cap, expected_fields):
    assert engine.fields == expected_fields
    assert len(engine.source.data) <= cap and len(engine.posts.data) <= cap
    assert engine.source.hits.keys() <= engine.source.data.keys()
    assert engine.posts.hits.keys() <= engine.posts.data.keys()
    if not cap:
        assert engine.items is engine.reply is None
    if engine.items is not None:
        assert len(engine.items) <= cap
        assert sorted(i for ids in engine.groups.values() for i in ids) == list(range(len(engine.items)))
        for key, ids in engine.groups.items():
            assert key in engine.source.data and ids == sorted(ids)
            assert all(engine.items[i] == key for i in ids)
        if engine.k is not None:
            assert engine.heads == sorted((-engine.source.data[x], ids[0])
                                          for x, ids in engine.groups.items())
    if expected_fields is not None:
        assert engine.reads.keys() == engine.source.data.keys()
        for name in expected_fields:
            assert engine.users.get(name, set()) == {x for x, deps in engine.reads.items() if name in deps}
        for key, value in engine.source.data.items():
            observed = set()

            def read(name):
                observed.add(name)
                return expected_fields[name]

            assert engine.post(engine.score(key, read)) == value
            assert observed == engine.reads[key]


def replay(score, post, initial, k, cap, trace, saved):
    fields = None if initial is None else initial.copy()
    supplied = None if initial is None else initial.copy()
    engine = kernel.make(score, post, supplied, k, cap)
    assert supplied == fields
    if supplied:
        supplied.clear()  # the stream must own an independent field map
    count = 0
    for items, changes in trace:
        before = tuple(list(items)), changes.copy()
        if fields is not None:
            fields.update(changes)
        want = direct(score, post, fields, k, items)
        result = engine.apply(items, changes)
        assert (items, changes) == before
        exact(result, want)
        invariant(engine, cap, fields)
        saved.append((result, want))
        count += len(items)
    return count


def hand(saved):
    def choose(x, read):
        if x == 1:
            return read("right" if read("use") else "left")
        return read("other") if x == 2 else 7

    fields = dict(use=0, left=32, right=38, other=34)
    items = (1, 2, 1, 0, 2, 1)
    trace = [(items, {}), (items, {"use": 1}), (items, {"left": 99}),
             (items, {"right": 17}), ((2, 1, 1, 0, 2, 1), {"right": 51, "other": 10})]
    full = [(3, 3, 3, 0, 3, 3)] * 3 + [(1, 3, 1, 0, 3, 1), (1, 5, 5, 0, 1, 5)]
    top = [(0, 1, 2)] * 3 + [(1, 4, 0), (1, 2, 5)]
    count = 0
    for k, expected in ((None, full), (3, top)):
        count += replay(choose, lambda n: n // 10, fields, k, 6, trace, saved)
        assert [x for x, _ in saved[-len(trace):]] == expected
    return count


def swept(saved):
    score = lambda x: x // 2
    post = lambda y: y * y
    scans = [tuple(range(first, first + 34, 2)) for first in range(1000, 1204, 34)]
    count = 0
    unique = (10, 11, 12, 13)
    for warmup in ([unique * 2], [unique, unique]):
        engine = kernel.make(score, post, None, None, 8)
        for items in [*warmup, *scans, unique]:
            answer = engine.apply(items, {})
            want = direct(score, post, None, None, items)
            exact(answer, want)
            invariant(engine, 8, None)
            assert set(unique) <= engine.source.data.keys()
            assert {5, 6} <= engine.posts.data.keys()
            saved.append((answer, want))
            count += len(items)
    return count


def moving(saved):
    def score(x, read):
        return read("value") if x in (1, 2) else 10

    initial = {"value": 10}
    # Non-first tied occurrences change places, then a key vanishes while
    # invalidated. Its next appearance coincides with another field change.
    trace = [((1, 2, 1, 2, 3, 4), {}),
             ((1, 2, 2, 1, 3, 4), {}),
             ((3, 2, 2, 4, 3, 4), {"value": 9}),
             ((1, 2, 2, 4, 3, 4), {"value": 11}),
             ((3, 2, 2, 4, 3, 4), {}),
             ((1, 2, 2, 4, 3, 4), {"value": 7})]
    return sum(replay(score, abs, initial, k, 6, trace, saved)
               for k in (None, 1, 3, 6))


def plain(x):
    return x * 11 if abs(x) > 12 else x // 3


def watched(x, read):
    if x % 7 == 0:
        return plain(x)
    if (read("mode") + x) % 2:
        return x + read("a") - 2 * read("a")
    if read("b") > 0:
        return (x // 4) + read("c")
    return x + read("b") + read("d")


def bucket(x):
    return -(x // 5) if x % 3 else 0


def random_trace(rng, fields, k):
    minimum = k or 0
    items = ()
    current = None if fields is None else fields.copy()
    large = 1 << 540
    pool = [-large, large, -(1 << 61) - 1, -1, 0, 1, 1 << 61] + list(range(-11, 12))
    for j in range(25):
        mode = j % 8
        if not items or mode == 0:
            items = tuple(rng.choice(pool) for _ in range(rng.randrange(minimum, 44)))
        elif mode in (2, 6):
            row = list(items)
            for _ in range(1 if mode == 2 else 2):
                row[rng.randrange(len(row))] = rng.choice(pool)
            items = tuple(row)
        elif mode == 3:
            items = tuple(reversed(items))
        elif mode == 4:
            items = (rng.choice(pool),) * max(minimum, rng.randrange(1, 33))
        elif mode == 7:
            items = () if k is None else items[:k]
        changes = {}
        if current:
            names = tuple(current)
            if j % 5 == 0:
                changes = {x: rng.choice(pool) for x in names}
            elif j % 5 == 1:
                changes = current.copy()
            elif j % 5 != 2:
                changes = {rng.choice(names): rng.choice(pool)}
            current.update(changes)
        yield items, changes


def main():
    saved = []
    total = hand(saved) + swept(saved) + moving(saved)
    fields = dict(mode=1, a=-22, b=0, c=21, d=1 << 512)
    for seed in (1, 2):
        rng = Random(seed)
        for cap in (0, 1, 3, 10, 64):
            for score, initial in ((plain, None), (watched, fields)):
                for k in (None, 1, 5, 13):
                    trace = random_trace(rng, initial, k)
                    total += replay(score, bucket, initial, k, cap, trace, saved)

    base = tuple(i % 29 for i in range(193))
    trace = [(base, {}), (base, {"a": 33}), (base, {"mode": 0}),
             (base, {"mode": 0}), (base, {"b": 5, "c": -100})]
    for j in (0, 63, 64, 128, 192):
        row = list(base)
        row[j] = (j + 1) << 250
        trace.append((tuple(row), {"a": j}))
    for k in (None, 1, 9, 193):
        total += replay(watched, bucket, fields, k, 193, trace, saved)
        total += replay(lambda x, read: -x, lambda x: x, {}, k, 193, trace[:1], saved)
    for result, want in saved:
        exact(result, want)
    assert total < 80000
    print("PASS", len(saved), "frames,", total, "items, all saved answers rechecked")


if __name__ == "__main__":
    main()
