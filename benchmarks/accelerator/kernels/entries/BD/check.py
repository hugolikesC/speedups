"""Small deterministic differential checks for every mapping and ranking mode."""

from random import Random

from kernel import make


HUGE = (1 << 170) + 81


def plain(x):
    return (x * 7 - x // 3) if x % 7 == 0 else x % 23 - 11


def watched(x, read):
    if x % 11 == 0:
        return x
    if read("mode") % 2:
        value = read("right")
        if x & 1:
            value += read("right")
    else:
        value = read("left")
    if value < read("pivot"):
        return read("low") - x % 17
    if value == read("pivot"):
        return x + value
    return value + read("high") * (x % 5)


def transform(value):
    if abs(value) > HUGE // 2:
        return -value
    return (value * value % 29) - 15


def answer(score, post, fields, items, k):
    values = []
    for item in items:
        raw = score(item) if fields is None else score(item, fields.__getitem__)
        values.append(post(raw))
    if k is None:
        return tuple(values)
    return tuple(sorted(range(len(items)), key=lambda i: (-values[i], i))[:k])


def exact(got, expected):
    assert type(got) is tuple and all(type(v) is int for v in got)
    assert got == expected, (got, expected)


def invariant(engine, capacity):
    # The two memo tables and every dependency must fit after each return.
    cache = engine._answers
    assert len(cache) <= capacity and len(cache.posts) <= capacity
    if engine._recent is not None:
        retained, reply = engine._recent
        assert len(retained) <= capacity and len(reply) <= capacity
        assert all(x in cache for x in retained)
    if not capacity:
        assert engine._recent is None and not cache.uses and not cache.users
    assert cache.uses.keys() <= cache.keys()
    for key, fields in cache.uses.items():
        assert all(key in cache.users.get(field, ()) for field in fields)
    for field, keys in cache.users.items():
        assert all(field in cache.uses[key] for key in keys)


def exercise(score, post, initial, k, capacity, frames):
    fields = None if initial is None else initial.copy()
    engine = make(score, post, initial, k, capacity)
    assert initial == fields
    if initial:
        initial.update({name: -HUGE for name in initial})
    keep = []
    count = 0
    for items, changes in frames:
        old = (tuple(list(items)), changes.copy())
        if fields is not None:
            fields.update(changes)
        expected = answer(score, post, fields, items, k)
        got = engine.apply(items, changes)
        assert (items, changes) == old
        invariant(engine, capacity)
        exact(got, expected)
        keep.append((got, expected))
        count += len(items)
    for got, expected in keep:
        exact(got, expected)
    return count


def hand():
    def route(x, read):
        if x < 0:
            return x
        return x + read("east" if read("choose") else "west")

    def half(v):
        return v // 2

    fields = {"choose": 0, "east": 7, "west": 7}
    a = make(route, half, fields, None, 8)
    b = make(route, half, fields, 3, 1)
    items = (0, 1, 0, -1, 4)
    first = a.apply(items, {})
    exact(first, (3, 4, 3, -1, 5))
    exact(b.apply(items, {}), (4, 1, 0))
    exact(a.apply(items, {"choose": 1}), first)
    exact(a.apply(items, {"west": -100}), first)
    exact(a.apply((), {"east": 9}), ())
    exact(a.apply(items, {"east": 9}), (4, 5, 4, -1, 6))
    exact(b.apply(items, {"west": -7, "east": HUGE}), (3, 4, 1))
    exact(first, (3, 4, 3, -1, 5))
    return 30


def randomized(rng, fields, k):
    for tick in range(20):
        n = rng.randrange(k or 0, 77) if tick or k else 0
        choices = (-HUGE, HUGE, 11, -2, 3, 0, 8, 19, -13)
        if tick % 5 == 0:
            items = tuple(range(-n, 0))
        elif tick % 5 == 1:
            items = tuple(rng.choice(choices) for _ in range(n))
        elif tick % 5 == 2:
            items = tuple(range(1000 * tick, 1000 * tick + n))
        else:
            items = tuple(rng.randrange(-20, 20) for _ in range(n))
        changes = {}
        if fields:
            for name in fields:
                if tick % 6 == 0 or rng.randrange(6) == 0:
                    changes[name] = rng.choice(choices)
            if tick % 4 == 1:
                changes["mode"] = tick // 4
        yield items, changes


def scans():
    total = 0
    cap = 96
    for n in (cap - 1, cap, cap + 1):
        base = tuple(range(n))
        blocks = (base, tuple(range(500, 500 + n)))
        for k in (None, 3):
            frames = [(blocks[i % 2], {}) for i in range(10)]
            total += exercise(plain, transform, None, k, cap, frames)
            tape = base * 6
            slices = [(tape[j:j + 17], {}) for j in range(0, len(tape), 17)]
            total += exercise(plain, transform, None, k if len(slices[-1][0]) >= 3 else None, cap, slices)
        engine = make(plain, transform, None, None, cap)
        for i in range(6):
            exact(engine.apply(base, {}), answer(plain, transform, None, base, None))
            invariant(engine, cap)
            assert tuple(engine._answers) == base[:cap]
            total += n

    # Periodic watched frames with local, broad and irrelevant changes.
    names = ("mode", "left", "right", "pivot", "low", "high", "unused")
    for k in (None, 1, 4, 57):
        fields = dict.fromkeys(names, 0)
        frames = []
        for t in range(12):
            items = tuple((x + 7 * t) % 97 for x in range(94 + t % 6))
            changes = ({"mode": 1}, {"unused": -1}, {}, {"right": 2},
                       {"pivot": 3, "low": -12}, dict.fromkeys(names, t))[t % 6]
            frames.append((items, changes))
        total += exercise(watched, transform, fields, k, cap, frames)
    return total


def phases():
    # Run two hot frames, a disjoint phase, a return and a new stable set.
    # Equal post values, shared raw scores and negative keys are intentional.
    total = 0
    for capacity in (0, 1, 16, 72):
        a = tuple(range(72))
        b = tuple(range(900, 972))
        c = tuple(i % 7 - 3 for i in range(150))
        frames = [(block, {}) for block in
                  (a, a, a[::-1], a[4:] + a[:4], b, a, c, c, c, c, b, b, a)]
        total += exercise(lambda x: x % 3, transform, None, 5, capacity, frames)
    return total


def main():
    rng = Random(112)
    total = hand() + scans() + phases()
    for k in (None, 1, 3, 15):
        for cap in (0, 1, 7, 27, 73, 10**40):
            for fn, state in ((plain, None), (watched, {"mode": 0, "left": 2,
                              "right": 3, "pivot": 1, "low": -1, "high": 1, "unused": 0})):
                frames = randomized(rng, tuple(state or ()), k)
                total += exercise(fn, transform, state, k, cap, frames)
    for k in (None, 5):
        feed = [(tuple(range(70)), {}), ((0,) * 120, {}), ((1, 2, 1, 4, 3), {})]
        total += exercise(lambda x, read: -x, transform, {}, k, 3, feed)
    assert 0 < total < 80000
    return total


if __name__ == "__main__":
    main()
