"""Small online correctness checks against full evaluation and stable sorting."""

from random import Random

from kernel import make


def plain(x):
    return 3 * x + 1


def gated(x, read):
    if x % 7 == 0:
        return x
    if read("switch") % 2:
        if read("route") % 3 == x % 3:
            return x + read("north") + read("north")
        return x - read("south")
    return x * read("scale") + read("west")


def post(x):
    return x // 2


def direct(score, transform, fields, k, items):
    if fields is None:
        results = tuple(transform(score(x)) for x in items)
    else:
        results = tuple(transform(score(x, fields.__getitem__)) for x in items)
    if k is None:
        return results
    return tuple(sorted(range(len(items)), key=lambda i: (-results[i], i))[:k])


def bounds(engine, capacity):
    keys = set(engine.sources)
    assert len(keys.union(engine.keys)) <= capacity
    assert len(engine.posts) <= capacity
    assert len(engine.keys) == len(engine.values) <= capacity
    assert engine.reply is None or len(engine.reply) <= capacity
    tracked = set()
    for names, group in engine.sources.groups.items():
        assert names and group and names <= engine.fields.keys()
        assert tracked.isdisjoint(group)
        tracked.update(group)
    assert tracked <= keys
    if keys:
        assert set(engine.keys) <= keys
    if not capacity:
        assert engine.reply is None and not engine.keys and not tracked


def verify(score, transform, initial, k, capacity, frames, hand=None):
    state = None if initial is None else initial.copy()
    original = None if state is None else state.copy()
    engine = make(score, transform, initial, k, capacity)
    assert initial == original
    saved = []
    total = 0
    for number, (items, change) in enumerate(frames):
        before = tuple(change.items())
        keys = tuple(list(items))
        if state is not None:
            state.update(change)
        expected = direct(score, transform, state, k, items)
        answer = engine.apply(items, change)
        if hand is not None:
            assert expected == hand[number]
        assert type(answer) is tuple and all(type(x) is int for x in answer)
        assert answer == expected, (number, k, capacity, items, change, answer, expected)
        assert initial == original and before == tuple(change.items()) and keys == items
        assert engine.fields == state
        bounds(engine, capacity)
        saved.append((answer, expected))
        total += len(items)
    for answer, expected in saved:
        assert answer == expected
    return total


def example():
    def score(x, read):
        return x if x % 4 == 0 else x + read("b" if read("switch") else "a")

    fields = {"switch": 0, "a": 2, "b": -2}
    keys = (3, 0, 3, 1, 4, 2)
    changes = ({}, {"b": 0}, {"switch": 1}, {"a": 8}, {"b": -4})
    jobs = tuple((keys, patch) for patch in changes)
    first = (2, 0, 2, 1, 2, 2)
    second = (1, 0, 1, 0, 2, 1)
    full = (first, first, second, second, (-1, 0, -1, -2, 2, -1))
    ranks = ((0, 2, 4), (0, 2, 4), (4, 0, 2), (4, 0, 2), (4, 1, 0))
    total = verify(score, post, fields, None, 6, jobs, full)
    total += verify(score, post, fields, 3, 6, jobs, ranks)
    board = make(score, post, fields, None, 1)
    fields["a"] = 99
    assert board.apply((1,), {}) == (1,)
    return total + 1


def phases():
    frames = []
    for version in range(1, 5):
        keys = [i if i < 3 else 1000 * version + i for i in range(160)]
        frames.append((tuple(keys), {}))
    for i, x in ((26, -100), (80, -200), (158, -300), (0, 100000)):
        keys[i] = x
        frames.append((tuple(keys), {}))
    for _ in range(3):
        frames.append((tuple(keys), {}))
    return frames


def adaptive():
    # Both later samples hit 12 of 32 keys. The first of them follows
    # intensive reuse, whereas the second follows just 12 actual hits.
    stream = make(plain, post, None, None, 64)
    batches = (tuple(range(12)) * 2 + tuple(range(8)),
               tuple(range(12)) + tuple(range(100, 120)),
               tuple(range(12)) + tuple(range(120, 140)))
    for items, retained in zip(batches, (12, 32, 0)):
        assert stream.apply(items, {}) == direct(plain, post, None, None, items)
        assert len(stream.sources) == retained
        bounds(stream, 64)
    return sum(map(len, batches))


def switches():
    fields = dict(switch=0, route=2, north=19, south=-7, scale=3, west=0)
    total = 0
    for k in (None, 5):
        sequence = phases()
        total += verify(plain, post, None, k, 160, sequence)
        total += verify(plain, post, None, k, 159, sequence)
        current = sequence[-1][0]
        for patch in ({"switch": 1}, {"west": 4}, {"route": 1}, {"north": -9},
                      {"switch": 0, "south": 16}, {"scale": -1}, {"scale": -1}):
            sequence.append((current, patch))
        total += verify(gated, post, fields, k, 160, sequence)
    # Promote an untraced frame after a reordering, then change the route.
    keys = tuple(range(32))
    seq = [(keys, {}), (keys[::-1], {}), (keys, {"switch": 1}),
           (keys, {"north": 17}), (keys, {"route": 0, "south": 7})]
    total += verify(gated, post, fields, 7, 32, seq)
    # A compact raw image and mostly distinct source keys.
    total += verify(lambda x: x % 3, post, None, 5, 12, phases())
    # A passing alignment sample can still conceal many off-sample edits.
    more = tuple(range(128))
    changed = tuple(x + 900 if x >= 16 and (x - 16) % 7 else x for x in more)
    total += verify(plain, post, None, None, 128, [(more, {}), (changed, {})])
    total += verify(lambda x, read: x, post, {}, 8, 9,
                    [((1, -1, 2, 2, 1, -3, 3, 0), {})] * 3)
    return total


def random_checks(seed):
    rng = Random(seed)
    huge = 1 << 550
    base = dict(switch=0, route=1, north=-huge, south=3, scale=-1, west=huge)
    names = tuple(base)
    sizes = (0, 24, 24, 73, 73, 17, 75, 75, 9, 65, 32, 0, 48, 48, 24, 24, 5, 64)
    total = 0
    for watched in (False, True):
        for k in (None, 1, 5):
            for capacity in (0, 1, 13, 80, 1 << 90):
                state = base.copy()
                frames = []
                prev = ()
                for i, size in enumerate(sizes):
                    n = max(k or 0, size)
                    if len(prev) == n:
                        xs = list(prev)
                        if i % 3 == 0:
                            rng.shuffle(xs)
                        elif i % 3 == 1:
                            xs[rng.randrange(n)] = -huge
                    elif i % 4 == 1:
                        xs = list(range(n))
                        rng.shuffle(xs)
                    else:
                        xs = [rng.choice((-huge, huge, 1, 0, -1, 2, 4, -7,
                                          rng.randrange(-30, 30))) for _ in range(n)]
                    changes = {}
                    if watched:
                        if i % 5 == 0:
                            changes = {name: rng.randrange(-4, 5) for name in names}
                        elif i % 5 == 1:
                            name = rng.choice(names)
                            changes[name] = state[name]
                        elif i % 5 == 2:
                            changes["switch"] = state["switch"] + 1
                        elif i % 5 == 3:
                            changes[rng.choice(names)] = rng.choice((huge, -huge, 0, 1))
                    state.update(changes)
                    prev = tuple(xs)
                    frames.append((prev, changes))
                total += verify(gated if watched else plain, post,
                                base if watched else None, k, capacity, frames)
    return total


def main():
    total = example() + adaptive() + switches() + random_checks(1) + random_checks(2)
    assert total < 80000
    print("PASS", total, "items across all four modes, capacities, rewrites,"
          " sparse edits, repeated frames, changing reads and retained replies")


if __name__ == "__main__":
    main()
