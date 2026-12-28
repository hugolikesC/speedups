"""Deterministic differential checks for the online batch loop."""

from random import Random

import kernel


BIG = 1 << 259
NAMES = ("east", "west", "north", "south", "x y", "Δ")


def plain(x):
    return x if x % 5 == 0 else (x * x + 3 * x) % 19 - 11


def watched(x, read):
    if x % 5 == 0:
        return x  # No dependencies.
    route = read("route")
    name = NAMES[(x + route) % len(NAMES)]
    value = read(name)
    if (x + value) % 2:
        value += read(name)
    if value % 3:
        value -= read(NAMES[(route - value) % len(NAMES)])
    return plain(x) + value


def project(raw):
    return -raw if abs(raw) >= BIG else (raw % 31) // 4 - 3


def reference(score, post, fields, items, k):
    if fields is None:
        row = tuple(post(score(x)) for x in items)
    else:
        row = tuple(post(score(x, fields.__getitem__)) for x in items)
    if k is None:
        return row
    return tuple(sorted(range(len(row)), key=lambda i: (-row[i], i))[:k])


def bounds(engine, limit):
    # White-box checks for the retained indexes, independent of the oracle.
    table = engine._answers
    assert len(table) <= limit and len(table.project) <= limit
    assert (engine._layout is None) == (engine._saved is None)
    if engine._layout is not None:
        assert len(engine._saved) <= len(engine._layout) <= limit
        assert all(x in table for x in engine._layout)
    if table.fields is not None:
        assert not table.seen
        for x, fields in table.deps.items():
            assert x in table
            assert all(x in table.users.get(s, ()) for s in fields)
        for name, group in table.users.items():
            assert group and all(name in table.deps[x] for x in group)


def verify(score, post, initial, k, limit, frames):
    fields = None if initial is None else initial.copy()
    engine = kernel.make(score, post, initial, k, limit)
    assert initial == fields
    if initial is not None:
        initial.clear()  # A private field snapshot must survive this.
    saved = []
    count = 0
    for items, changes in frames:
        old = (tuple(list(items)), changes.copy())
        if fields is not None:
            fields.update(changes)
        want = reference(score, post, fields, items, k)
        got = engine.apply(items, changes)
        assert old == (items, changes)
        assert type(got) is tuple and all(type(v) is int for v in got)
        assert got == want, (k, limit, count, got, want)
        bounds(engine, limit)
        saved.append((got, want, items, changes, old))
        count += len(items)
    assert all(got == want and (items, changes) == old
               for got, want, items, changes, old in saved)
    return count


def hand():
    def choose(x, read):
        if x < 0:
            return -4
        if x == 0:
            return read("left") + read("left")
        return read("right") if read("side") else read("left")

    state = {"left": 4, "right": 5, "side": 0}
    items = (1, 0, 1, -8, 2)
    full = kernel.make(choose, lambda x: x // 2, state, None, 5)
    rank = kernel.make(choose, lambda x: x // 2, state, 3, 5)
    first = full.apply(items, {})
    assert first == (2, 4, 2, -2, 2)
    assert rank.apply(items, {}) == (1, 0, 2)
    # Switching branches changes dependencies while preserving the display.
    assert full.apply(items, {"side": 1}) == first
    assert rank.apply(items, {"side": 1}) == (1, 0, 2)
    assert full.apply((), {"right": 9}) == ()
    assert full.apply(items, {}) == (4, 4, 4, -2, 4)
    assert rank.apply(items, {"right": 9}) == (0, 1, 2)
    assert first == (2, 4, 2, -2, 2)
    return 6 * len(items)


def batches(seed, minimum):
    rng = Random(seed)
    for r, width in enumerate((1, 5, 23, 57)):
        palette = [rng.randrange(-50, 51) for _ in range(width)]
        palette[0] = (-1) ** r * 5 * BIG
        small = tuple(rng.choice(palette) for _ in range(max(minimum, r * 2 + 1)))
        cold = list(range(200 * r - 300, 200 * r - 184 + 3 * r))
        rng.shuffle(cold)
        if r:
            cold[-r:] = cold[:r]
        hot = tuple(rng.choice(palette) for _ in range(100))
        broad = {s: rng.randrange(-100, 101) for s in NAMES}
        broad["route"] = rng.randrange(17)
        yield small, {}
        yield tuple(cold), {"route": r}
        yield small[::-1], {NAMES[r]: 2 * BIG + r}
        yield hot, broad
        yield hot, {"east": broad["east"]}  # No change.
        yield hot[:minimum], {"route": -r - 1}


def main():
    count = hand()
    for k in (None, 1, 3, 13):
        for limit in (0, 1, 5, 32, 97, 256):
            count += verify(plain, project, None, k, limit,
                            ((a, {}) for a, _ in batches(1, k or 0)))
            fields = dict.fromkeys(NAMES + ("route",), 0)
            count += verify(watched, project, fields, k, limit, batches(2, k or 0))

    hot = (BIG, -BIG, 5, -4) * 256
    scan = tuple(range(1023)) + (1,)
    mixed = [(hot, {}), (hot[:4], {}), (scan, {}), (hot[:4], {}), (hot[::-1], {})]
    count += verify(lambda x, read: x, project, {}, None, 4, mixed)
    count += verify(lambda x: x, project, None, 3, 4, mixed)
    fields = dict.fromkeys(NAMES + ("route",), 0)
    edits = ({}, {}, {"route": 1, "west": BIG}, {}, {"route": 2})
    count += verify(watched, project, fields, 3, 4,
                    ((row, change) for (row, _), change in zip(mixed, edits)))

    # One repeated position per sixteen, then one extra repeat. The top
    # five include a cutoff tie, with only two copies of the highest score.
    unique = tuple(range(96))
    few = unique[:-6] + unique[:6]
    more = unique[:-7] + unique[:7]
    ceiling = (BIG, -1, 7, 7, BIG, 7, 7, 7) + tuple(range(-90, -2))
    for limit in (0, 1, 9, BIG):
        rows = (few, more, ceiling, ceiling[::-1], (BIG,) * 7, unique, few)
        count += verify(lambda x: x, lambda v: v, None, 5, limit,
                        ((row, {}) for row in rows))
    assert count < 80000
    return count


if __name__ == "__main__":
    main()
