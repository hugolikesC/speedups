"""Deterministic differential checks against uncached chronological evaluation."""

from random import Random

import kernel


def direct(items, fields, score, post, k):
    if fields is None:
        results = tuple(post(score(x)) for x in items)
    else:
        results = tuple(post(score(x, fields.__getitem__)) for x in items)
    if k is None:
        return results
    return tuple(sorted(range(len(items)), key=lambda i: (-results[i], i))[:k])


def check_storage(engine, bound, watched):
    # White-box checks of the retention rules, separate from the oracle.
    cache = engine.cache
    assert len(cache) <= bound and len(cache.posts) <= bound
    if watched:
        keys = set()
        for signature, members in cache.groups.items():
            assert members and keys.isdisjoint(members)
            keys.update(members)
            for name in signature:
                assert signature in cache.index[name]
        assert keys <= set(cache)
        if not cache.broad:
            assert keys == set(cache)
        for name, signatures in cache.index.items():
            assert signatures and all(name in s and s in cache.groups for s in signatures)
    if engine.layout is not None:
        assert bound and len(engine.layout) <= bound
        assert set(engine.layout) <= set(cache)
        assert len(engine.values) == len(engine.layout)
        assert len(engine.reply) <= bound
    else:
        assert engine.values is engine.reply is engine.positions is None


def run(score, post, initial, k, capacity, frames):
    fields = None if initial is None else dict(initial)
    supplied = None if initial is None else dict(initial)
    engine = kernel.make(score, post, supplied, k, capacity)
    assert supplied == fields
    if supplied:
        # A caller can change its own dictionary after construction.
        supplied[next(iter(supplied))] += 7919
    untouched = None if supplied is None else dict(supplied)
    saved = []
    total = 0
    for step, (items, changes) in enumerate(frames):
        before = tuple(list(items)), dict(changes)
        if fields is not None:
            fields.update(changes)
        want = direct(items, fields, score, post, k)
        got = engine.apply(items, changes)
        assert (items, changes) == before and supplied == untouched
        assert type(got) is tuple and all(type(x) is int for x in got)
        assert got == want, (k, capacity, step, items, changes, got, want)
        check_storage(engine, capacity, fields is not None)
        saved.append((got, want))
        total += len(items)
    for got, want in saved:
        assert got == want
    return total


def hand():
    def routed(key, read):
        if key < 0:
            return 9
        return key + read("north" if read("gate") else "south")

    def halve(x):
        return x // 2

    fields = {"gate": 0, "north": 6, "south": 6, "extra": 42}
    items = (2, 1, -1, 2)
    changes = ({}, {"gate": 1}, {"north": 4}, {"south": 20}, {"gate": 0})
    full = ((4, 3, 4, 4), (4, 3, 4, 4), (3, 2, 4, 3), (3, 2, 4, 3), (11, 10, 4, 11))
    top = ((0, 2), (0, 2), (2, 0), (2, 0), (0, 3))
    for k, want in ((None, full), (2, top)):
        engine = kernel.make(routed, halve, fields, k, 4)
        assert tuple(engine.apply(items, edit) for edit in changes) == want
    return 2 * len(items) * len(changes)


def plain(x):
    return (x % 13) - (x // 5)


def branch(x, read):
    if x % 11 == 0:
        return x
    g = x % 4
    selector = read("switch" + str(g))
    name = "level" + str((selector + g) % 8)
    level = read(name)
    if selector % 3 == 0:
        return x + level + read(name)
    if level < 0:
        return x - read("offset") + selector
    return x + level - read("switch" + str(g))


def bin_value(x):
    return x // 7


def settings():
    data = {"switch" + str(i): i for i in range(4)}
    data.update({"level" + str(i): 2 * i - 6 for i in range(8)})
    data["offset"] = 21
    return data


def random_checks(seed):
    rng = Random(seed)
    pool = tuple(range(-8, 16)) + (1 << 257, -(1 << 333), 10**80 + 3)
    total = 0
    for initial, score in ((None, plain), (settings(), branch), ({}, lambda x, read: plain(x))):
        names = tuple(initial or ())
        for k in (None, 1, 3, 11):
            frames = []
            for i in range(20):
                if i % 4 == 2:
                    items = tuple(list(frames[-1][0]))
                else:
                    length = (k or 0) if i % 7 == 0 else rng.randint(k or 0, 31)
                    items = tuple(rng.choice(pool) for _ in range(length))
                count = (0, 1, 2, len(names))[i % 4] if names else 0
                changes = {name: rng.choice(pool) for name in rng.sample(names, count)}
                frames.append((items, changes))
            for capacity in (0, 1, 5, 16, 40):
                total += run(score, bin_value, initial, k, capacity, frames)
    return total


def phases():
    data = settings()
    items = tuple(range(96)) + tuple(range(15)) * 2
    frames = [(items, {})]
    for revision in range(1, 6):
        changes = {name: value + revision * 7 for name, value in data.items()
                   if name != "offset"}
        frames.append((items, changes))
    for i in range(10):
        name = ("level" if i % 2 else "switch") + str(i % 4)
        frames.append((items, {name: i - 5}))
    for _ in range(5):
        frames.append((tuple(list(items)), {"offset": 21}))
    frames.extend(((items[::-1], {}), (items, {})))
    return sum(run(branch, bin_value, data, k, len(items), frames)
               for k in (None, 1, 3))


def shared_reads():
    def score(x, read):
        return x * read("a") + read("b") - read("c")

    fields = {"a": 1, "b": 2, "c": 3, "d": 4}
    items = tuple(range(64))
    engine = kernel.make(score, bin_value, fields, None, 64)
    edits = ({}, {"a": 2, "b": 5, "c": 11}, {"c": 11}, {"a": 1}, {"d": 6})
    for i, change in enumerate(edits):
        fields.update(change)
        reply = engine.apply(items, change)
        assert reply == direct(items, fields, score, bin_value, None)
        check_storage(engine, 64, True)
        if i in (1, 2):
            assert engine.cache.broad and not engine.cache.groups
        else:
            assert not engine.cache.broad and len(engine.cache.groups) == 1
            assert sum(map(len, engine.cache.index.values())) == 3
    return len(items) * len(edits)


def sparse_ranks():
    # Repeated positions, ties, a promoted outsider, a demoted winner,
    # then a branch change with equal raw value but different dependencies.
    def score(x, read):
        if x == 3 and read("gate"):
            return read("mirror")
        return read(str(x))

    data = {str(i): 200 - i for i in range(80)}
    data.update(gate=0, mirror=197)
    items = tuple(range(80)) + (1, 3, 1)
    frames = [(items, changes) for changes in (
        {}, {"gate": 1}, {"3": 1000}, {"mirror": 202}, {"70": 202},
        {"mirror": -1}, {"1": 202}, {"70": 0}, {"1": -30}, {"0": -500},
        {"gate": 0}, {"gate": 0}, {"23": 177}, {}, {"1": 1000, "3": 1000})]
    return sum(run(score, lambda x: x, data, k, len(items), frames)
               for k in (None, 2, 5, 83))


def main():
    total = hand() + phases() + shared_reads() + sparse_ranks()
    for seed in (1, 2):
        total += random_checks(seed)
    assert total < 80000
    print("PASS", total, "input positions across all checks")


if __name__ == "__main__":
    main()
