"""Direct differential checks plus bounds and group membership invariants."""

from random import Random

import kernel


def _bounds(stream, fields, cap):
    source = stream.source
    assert len(source) <= cap and len(stream.posts) <= cap
    assert stream.fields == fields
    if stream.last_items is not None:
        assert cap and len(stream.last_items) <= cap
        assert len(stream.last_values) == len(stream.last_items)
        assert len(stream.last_answer) <= cap
        assert set(stream.last_items) <= source.keys()
    else:
        assert stream.last_values is stream.last_answer is None

    if fields is not None and cap:
        assert source.pending is source.selected is None
        reverse = {}
        keys = set()
        for signature, group in source.groups.items():
            assert group and keys.isdisjoint(group)
            assert len(group) == len(set(group))
            keys.update(group)
            for name in signature:
                reverse.setdefault(name, set()).add(signature)
        assert keys == source.keys()
        assert reverse == source.index
        assert not source.trace


def _job(score, post, initial, frames, k, cap, hand=None, first_groups=None):
    fields = None if initial is None else initial.copy()
    supplied = None if fields is None else fields.copy()
    engine = kernel.make(score, post, supplied, k, cap)
    assert supplied == fields
    if supplied is not None:
        for name in supplied:
            supplied[name] += 101  # The caller can reuse its input dictionary.
    saved = []
    total = 0
    for number, (items, changes) in enumerate(frames):
        before = tuple(list(items)), tuple(changes.items())
        if fields is None:
            values = tuple(post(score(x)) for x in items)
        else:
            fields.update(changes)
            values = tuple(post(score(x, fields.__getitem__)) for x in items)
        want = values
        if k is not None:
            assert 0 < k <= len(items)
            order = sorted(range(len(items)), key=lambda i: (-values[i], i))
            want = tuple(order[:k])
        if hand is not None:
            assert want == hand[number]
        got = engine.apply(items, changes)
        assert type(got) is tuple and all(type(x) is int for x in got)
        assert got == want, (number, k, cap, got, want)
        assert (items, tuple(changes.items())) == before
        _bounds(engine, fields, cap)
        if first_groups is not None and number == 0:
            assert {s: len(g) for s, g in engine.source.groups.items()} == first_groups
        saved.append((got, want))
        total += len(items)
    assert all(got == want for got, want in saved)
    return total


def _hand():
    def score(x, read):
        if x == 0:
            return -1
        if x < 0:
            return read("side")
        return x + read("right" if read("mode") else "left")

    initial = dict(mode=0, left=6, right=12, side=8)
    items = (2, 1, 0, 2, -5)
    frames = [(items, change) for change in
              ({}, {"right": 0}, {"mode": 1}, {"mode": 1, "left": 90},
               {"right": 8, "side": 11})]
    a, b, c = (4, 3, -1, 4, 4), (1, 0, -1, 1, 4), (5, 4, -1, 5, 5)
    u, v = (0, 3, 4), (4, 0, 3)
    return sum(_job(score, lambda x: x // 2, initial, frames, k, 5, expected)
               for k, expected in ((None, (a, a, b, b, c)), (3, (u, u, v, v, u))))


def _watched(x, read):
    group = x % 7
    if group == 0:
        return x
    if group == 1:
        return x + read("a")
    if group == 2:
        return x + read("b") - read("b") // 2
    if group == 3:
        return x + read("scale") + read("a")
    if group == 4:
        return x + read("a") + read("scale")
    gate = read("gate")
    y = read("a" if (gate + x) % 2 else "b")
    if y % 3 == 1:
        return x - read("bonus") + y * read("scale")
    return y * (x + 1) + read("gate")


def _plain(x):
    return x * (x % 11 - 4) + x // 7


def _post(x):
    return x // 5 if x % 6 else 0


def _random(seed, initial):
    rng = Random(seed)
    pool = [-(1 << 177), (1 << 201) + 3, -5, 0, 7] + list(range(-11, 17))
    sizes = (8, 24, 12, 68, 24, 16, 36, 36, 25, 8,
             70, 24, 12, 32, 8, 75, 14, 15, 80, 22)
    fields = None if initial is None else initial.copy()
    frames = []
    for t, n in enumerate(sizes):
        changes = {}
        if fields:
            if t % 6 == 1:
                changes = {"a": fields["a"], "gate": fields["gate"]}
            elif t % 6 == 2:
                changes = {"gate": fields["gate"] + 1}
            elif t % 6 == 3:
                changes = {name: rng.choice(pool) for name in fields}
            elif t % 6 == 4:
                changes = {"unused": t}
            elif t % 6 == 5:
                changes = {rng.choice(tuple(fields)): rng.choice(pool)}
            fields.update(changes)
        if t == 7:
            items = frames[-1][0][::-1]
        else:
            items = tuple(rng.choice(pool) if rng.randrange(4)
                          else rng.randrange(-350, 350) for _ in range(n))
        frames.append((items, changes))
    return frames


def _mixed():
    count = 0
    initial = dict(gate=0, a=4, b=-8, scale=1 << 130, bonus=6, unused=2)
    for seed in (1, 2):
        for score, fields in ((_plain, None), (_watched, initial)):
            frames = _random(seed, fields)
            for cap in (0, 1, 7, 31, 130):
                for k in (None, 1, 8):
                    work = frames.copy()
                    if k is None:
                        work.insert(2, ((), {} if fields is None else {"gate": 3}))
                        work.append(((), {}))
                    count += _job(score, _post, fields, work, k, cap)
    empty = [((), {}), ((-2, -2, 2, 4), {}), ((), {}), ((4, 9), {})]
    for cap in (0, 1, 1 << 98):
        count += _job(lambda x, read: x, _post, {}, empty, None, cap)
    hot = (1, 2, 1, 0, 2, 0)
    crowded = [(hot, {}), (hot, {"unused": 1}), (hot[::-1], {"a": 0}),
               ((0, 5, 0, 7, 4, 3, 4), {}), ((3, 4, 7), {"scale": -1}),
               ((3, 4, 7), {"gate": 9}), (hot, {"b": 41})]
    for k in (None, 3):
        count += _job(_watched, _post, initial, crowded, k, 3)
    return count


def _plates():
    count = 0
    rng = Random(2)
    for base in (0, -7, 1 << 158):
        frames = []
        for size in (0, 1, 2, 6, 8, 9, 40):
            values = [base] * 128
            places = rng.sample(range(1, 63), size)
            for j, pos in enumerate(places):
                values[pos] = base + (-1, 1, 1, -2, 7)[j % 5]
            frames.append((tuple(values), {}))
        # Outliers at the sampled positions can defeat the sparse guess.
        frames.append(((base - 1,) + (base,) * 126 + (base - 1,), {}))
        for k in (2, 119, 126, 128):
            count += _job(int, int, None, frames, k, 128)

    def score(x, read):
        z = read("base")
        if x % 31 == 0 and read("live"):
            return z + read("upper" if x >= 0 else "lower")
        return z

    fields = dict(base=0, live=1, upper=1 << 180, lower=-(1 << 199))
    items = tuple(range(-63, 65))
    changes = ({}, {"upper": 0}, {"base": -11}, {"live": 0},
               {"lower": 3}, {"live": 1}, {"upper": 3}, {"base": 0})
    frames = [(items if i % 3 else items[::-1], edit)
              for i, edit in enumerate(changes)]
    groups = {frozenset(("base",)): 123,
              frozenset(("base", "live", "upper")): 3,
              frozenset(("base", "live", "lower")): 2}
    for cap in (0, 1, 9, 127, 128, 320):
        count += _job(score, int, fields, frames, 127, cap,
                      first_groups=groups if cap >= 128 else None)
    return count


def main():
    total = _hand() + _mixed() + _plates()
    assert 0 < total < 80_000


if __name__ == "__main__":
    main()
