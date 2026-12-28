"""Small deterministic differential tests. Run directly with Python 3.10+."""

from random import Random

import kernel


BIG = (1 << 235) + 95
FIELDS = {"route": 0, "left": -3, "right": 8, "gate": 1, "bias": 3, "unused": 0}


def plain(x):
    return (x * x - 3 * x) % 71 - 36 if x % 4 else x


def watched(x, read):
    if x % 5 == 0:
        return x
    name = "left" if (read("route") + x) % 2 else "right"
    v = read(name) + plain(x)
    if (v + read("gate")) % 3:
        v -= read("bias") * read(name)
    return v


def post(x):
    return x * (1 << 126) if x % 6 == 0 else 4 - abs(x % 19 - 8)


def check_state(obj, cap):
    for bank in (obj.sources, obj.posts):
        assert len(bank.data) <= cap
        assert bank.cold.isdisjoint(bank.paid)
        assert bank.cold | bank.paid == bank.data.keys()
    if obj.previous_items is not None:
        assert len(obj.previous_items) <= cap
        assert set(obj.previous_items) == obj.previous_keys <= obj.sources.data.keys()
        assert len(obj.reply) <= cap
    else:
        assert obj.previous_keys is obj.reply is None
    assert max(len(obj.previous_values), len(obj.head)) <= cap
    assert obj.coarse <= obj.sources.data.keys()
    assert obj.reads.keys() <= obj.sources.data.keys()
    assert obj.coarse.isdisjoint(obj.reads)
    for key, names in obj.reads.items():
        assert len(set(names)) == len(names)
        for name in names:
            assert key in obj.reverse.get(name, ())
    for name, keys in obj.reverse.items():
        for key in keys:
            assert name in obj.reads[key]


def exercise(frames, score, finish, initial, k, cap, known=None):
    private = None if initial is None else initial.copy()
    obj = kernel.make(score, finish, private, k, cap)
    assert private == initial
    if private:
        private.clear()  # The processor must own its field snapshot.
    fields = None if initial is None else initial.copy()
    saved = []
    total = 0
    for step, (items, changes) in enumerate(frames):
        old_items = tuple(list(items))
        old_changes = changes.copy()
        if fields is None:
            expected = tuple(finish(score(x)) for x in items)
        else:
            fields.update(changes)
            expected = tuple(finish(score(x, fields.__getitem__)) for x in items)
        if k is not None:
            expected = tuple(sorted(range(len(items)), key=lambda i: (-expected[i], i))[:k])
        if known is not None:
            assert expected == known[step]
        got = obj.apply(items, changes)
        assert got == expected, (k, cap, step, got, expected)
        assert type(got) is tuple and all(type(x) is int for x in got)
        assert items == old_items and changes == old_changes
        assert not private
        saved.append((items, old_items, changes, old_changes, got, expected))
        check_state(obj, cap)
        total += len(items)
    for items, old_items, changes, old_changes, got, expected in saved:
        assert got == expected and items == old_items and changes == old_changes
    return total


def hand():
    def choose(x, read):
        if x == 0:
            return 0
        name = "left" if read("route") == 0 else "right"
        return x + read(name) + read(name)

    items = (1, 0, 4, -2, 1)
    initial = {"route": 0, "left": 1, "right": -2}
    frames = [(items, d) for d in ({}, {"right": -1}, {"route": 1}, {"right": 0})]
    a = (-3, 0, -6, 0, -3)
    b = (1, 3, 0)
    values = [a, a, (-1, 0, -2, -4, -1), (-1, 0, -4, -2, -1)]
    ranks = [b, b, (1, 0, 4), (1, 0, 4)]
    return sum(exercise(frames, choose, lambda x: -abs(x), initial, k, cap, answers)
               for k, answers in ((None, values), (3, ranks)) for cap in (0, 1, 5))


def credits():
    # Two different source keys can earn a credit for the same post input.
    stream = kernel.make(lambda x: x % 100, post, None, None, 8)
    hot = (0, 1, 2, 3)
    total = 0
    for items in (tuple(range(8)), hot, tuple(range(100, 104)), tuple(range(10, 30))):
        assert stream.apply(items, {}) == tuple(post(x % 100) for x in items)
        total += len(items)
        check_state(stream, 8)
    assert set(hot) <= stream.posts.data.keys()
    # Repeated hot requests alternate with sweeps much larger than capacity.
    stream = kernel.make(plain, post, None, None, 8)
    for items in (hot, hot, tuple(range(20, 50)), hot, tuple(range(50, 80))):
        assert stream.apply(items, {}) == tuple(post(plain(x)) for x in items)
        assert set(hot) <= stream.sources.data.keys()
        check_state(stream, 8)
        total += len(items)
    # A coarse cohort must return to precise traces on a stable working set.
    stream = kernel.make(watched, post, FIELDS, None, 48)
    fields = FIELDS.copy()
    for step, changes in enumerate(({}, {}, {"route": 1}, {"bias": 7}, {"unused": -8})):
        items = tuple(range(48)) if step == 0 else tuple(range(100, 148))
        fields.update(changes)
        assert stream.apply(items, changes) == tuple(
            post(watched(x, fields.__getitem__)) for x in items
        )
        assert bool(stream.coarse) == (step == 1)
        check_state(stream, 48)
        total += len(items)
    return total


def random_cases():
    total = 0
    rng = Random(40973)
    cases = [(plain, None), (lambda x, read: plain(-x), {}), (watched, FIELDS)]
    for score, initial in cases:
        for k in (None, 1, 3, 7):
            for cap in (0, 1, 4, 14, 80, BIG):
                fields = dict(initial or {})
                frames = []
                for step in range(12):
                    n = rng.randint(k or 0, 18)
                    if step == 0:
                        n = k or 0
                    bag = [-BIG, BIG, 0, 0, 1, -1, 3, 3, 5, 6, 8, 9, 15, 16, 18]
                    if step % 6 == 3:
                        bag = [rng.randrange(-1000, 1000) for _ in range(19)]
                    items = tuple(rng.choices(bag, k=n))
                    if step % 6 == 1:
                        items = frames[-1][0][::-1]
                    if step % 6 == 5:
                        items = frames[-1][0]
                    changes = {}
                    if fields:
                        if step % 6 == 2:
                            changes = {name: rng.randint(-6, 6) for name in fields}
                        elif step % 6 == 4:
                            changes = fields.copy()
                        elif step % 6 not in (0, 5):
                            changes[rng.choice(tuple(fields))] = rng.choice([BIG, -BIG, 1, 3, 4])
                        fields.update(changes)
                    frames.append((items, changes))
                total += exercise(frames, score, post, initial, k, cap)
    return total


def phases():
    rng = Random(80327)
    total = 0
    for score, initial in ((plain, None), (watched, FIELDS)):
        frames = []
        for step in range(4):
            changing = list(range(300 * step + 10, 300 * step + 98))
            rng.shuffle(changing)
            items = [0, 1, 2, 3, 0, 1, 2, 3] + changing
            frames.append((tuple(items), {"route": step} if initial else {}))
        for step in range(7):
            items[rng.randrange(96)] = -BIG + step
            edits = {1: {"right": 19}, 3: {"route": 4}, 5: {"gate": -8}}
            frames.append((tuple(items), edits.get(step, {}) if initial else {}))
        for step in range(4):
            frames.append((tuple(items), {"unused": step} if initial else {}))
        frames.append((tuple(reversed(items)), {"bias": BIG} if initial else {}))
        for k, cap in ((None, 13), (1 if initial is None else 7, 96)):
            total += exercise(frames, score, post, initial, k, cap)
    # Drain a tied prefix one candidate at a time, then improve outsiders.
    rows = [7] * 64
    frames = [(tuple(rows), {})]
    for i in range(14):
        rows[i] = -1
        frames.append((tuple(rows), {}))
    for i in range(63, 57, -1):
        rows[i] = 10
        frames.append((tuple(rows), {}))
    for k in (1, 7):
        total += exercise(frames, int, int, None, k, 64)
    return total


if __name__ == "__main__":
    counts = (hand(), credits(), random_cases(), phases())
    assert sum(counts) < 80000
    print("PASS hand, credits, randomized, phases", counts, "items", sum(counts))
