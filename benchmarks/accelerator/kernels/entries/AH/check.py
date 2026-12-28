"""Small standalone differential checks. Run with assertions enabled."""

from random import Random

import kernel


def _offers(x, read):
    if x < 0:
        return -x
    name = ("east", "west")[(x + read("select")) % 2]
    return x + read(name) + read(name)


def _band(x):
    return x // 3


def _hand():
    items = (2, 1, 0, 1, -8)
    initial = dict(select=0, east=2, west=5, unused=-5)
    full = kernel.make(_offers, _band, initial, None, 8)
    rank = kernel.make(_offers, _band, initial, 3, 8)
    assert initial == dict(select=0, east=2, west=5, unused=-5)
    initial.clear()
    first = full.apply(items, {})
    assert first == (2, 3, 1, 3, 2)
    assert rank.apply(items, {}) == (1, 3, 0)
    for changes in (dict(unused=8), dict(east=2, select=0)):
        assert full.apply(items, changes) == first
        assert rank.apply(items, changes) == (1, 3, 0)
    changes = dict(select=1, east=7, unused=0)
    assert full.apply(items, changes) == (4, 5, 3, 5, 2)
    assert rank.apply(items, changes) == (1, 3, 0)
    assert full.apply((), dict(west=-5)) == ()
    assert full.apply(items, {}) == (-3, 5, -4, 5, 2)
    assert rank.apply(items, dict(west=-5)) == (1, 3, 4)
    assert first == (2, 3, 1, 3, 2)
    return 50


def _plain(x):
    return (x * (x - 13)) % 29 - 17 if x & 1 else x - 4


def _no_reads(x, read):
    return _plain(x)


def _route(x, read):
    if x % 7 == 0:
        return x - 9
    selector = (x + read("switch")) % 3
    name = ("a", "b", "c")[selector]
    amount = read(name)
    if (amount ^ x) & 2:
        source = "high" if read("gate") > x else "low"
        amount += 2 * read(source) - read("switch")
    return x * read(name) + amount + read(name)


def _post(x):
    return -(x // 9) if x % 5 else x % 17


def _expected(score, post, fields, k, items):
    if fields is None:
        results = tuple(post(score(x)) for x in items)
    else:
        def read(name):
            return fields[name]
        results = tuple(post(score(x, read)) for x in items)
    if k is None:
        return results
    return tuple(sorted(range(len(items)), key=lambda i: (-results[i], i))[:k])


def _state(stream, capacity, fields):
    # Structural checks in addition to independent value comparisons.
    table = stream.answers
    assert table.fields == fields
    assert len(table) <= capacity and len(stream.posts) <= capacity
    if stream.last is not None:
        assert len(stream.last) <= capacity
        assert all(x in table for x in stream.last)
    linked = set()
    for signature, keys in table.groups.items():
        assert signature and keys
        for name in signature:
            assert signature in table.users[name]
        for key in keys:
            assert key in table and key not in linked
            linked.add(key)
    for name, signatures in table.users.items():
        for signature in signatures:
            assert name in signature and signature in table.groups


def _exercise(score, post, initial, k, capacity, frames):
    fields = None if initial is None else initial.copy()
    original = None if initial is None else initial.copy()
    stream = kernel.make(score, post, initial, k, capacity)
    previous = []
    count = 0
    for items, changes in frames:
        saved_items = tuple(list(items))
        saved_changes = changes.copy()
        if fields is not None:
            fields.update(changes)
        expected = _expected(score, post, fields, k, items)
        result = stream.apply(items, changes)
        assert type(result) is tuple and all(type(x) is int for x in result)
        assert result == expected, (capacity, k, items, changes, result, expected)
        assert initial == original and items == saved_items and changes == saved_changes
        _state(stream, capacity, fields)
        previous.append((result, expected, changes, saved_changes))
        count += len(items)
    for result, expected, changes, saved in previous:
        assert result == expected and changes == saved
    return count


def _changes(rng, step, fields):
    if not fields:
        return {}
    names = tuple(fields)
    if step % 7 == 0:
        updates = {name: rng.randrange(-15, 16) for name in names}
    elif step % 7 == 1:
        updates = {"idle": 2**160 + step}
    elif step % 7 == 2:
        updates = fields.copy()
    elif step % 7 == 3:
        updates = {"switch": fields["switch"] + 1, "gate": -2**148}
    elif step % 7 == 4:
        updates = {rng.choice(names): rng.randrange(-8, 9)}
    elif step % 7 == 5:
        updates = {"b": -(2**200) + step, "high": 2**136}
    else:
        updates = {}
    fields.update(updates)
    return updates


def _frames(rng, initial, k):
    fields = initial.copy() if initial else {}
    previous = tuple(range(9))
    pool = tuple(range(-11, 12)) + (2**140 + 1, -2**170, 2**201 - 1)
    for step in range(28):
        size = rng.randrange(k or 0, 42)
        mode = step % 9
        if mode == 0:
            items = tuple(rng.choices(pool, k=size))
        elif mode == 1:
            items = previous
        elif mode == 2:
            items = tuple(reversed(previous))
        elif mode == 3:
            items = (rng.choice(pool),) * size
        elif mode == 4:
            items = () if k is None else tuple(range(k))
        elif mode == 5:
            items = tuple(range(step * 100, step * 100 + size))
        elif mode == 6:
            items = tuple(rng.sample(previous, len(previous)))
        else:
            items = tuple(rng.choices(pool[:5], k=size))
        yield items, _changes(rng, step, fields)
        previous = items


def _switching():
    # Cold start, unrelated work, returning shuffled work, reuse, no-op
    # and unused changes, then full invalidation and a second cold run.
    first = tuple(range(64))
    unrelated = tuple(range(1000, 1064))
    rotated = unrelated[32:] + unrelated[:32]
    fields = dict(east=2, west=3, select=0, unused=7)
    stream = kernel.make(_offers, _band, fields, None, 96)
    steps = (
        (first, {}, False),
        (unrelated, {}, True),
        (rotated, {"unused": 10}, False),
        (unrelated, {"east": 2}, False),
        (unrelated, {"unused": 11}, False),
        (unrelated, {"select": 1}, True),
        (unrelated, {"select": 2}, True),
        (rotated, {"unused": 13}, False),
    )
    state = fields.copy()
    for items, changes, pilot in steps:
        state.update(changes)
        result = stream.apply(items, changes)
        assert result == _expected(_offers, _band, state, None, items)
        _state(stream, 96, state)
        assert stream.pilot == pilot
    return sum(len(items) for items, _, _ in steps)


def _few_scores(x):
    return ((x % 4) - 2) << 140


def _limits():
    # A different set of source keys in every batch, but the same raw scores.
    stream = kernel.make(_few_scores, _post, None, 12, 90)
    for base in (0, 200, 400):
        items = tuple(range(base, base + 65))
        result = stream.apply(items, {})
        assert result == _expected(_few_scores, _post, None, 12, items)
        assert stream.post_hot and len(stream.posts) == 4
        _state(stream, 90, None)

    # Overflow by one, then by much more than the resident table. Recheck
    # retained keys with changed dependencies and reordered tied positions.
    first = tuple(range(6)) * 5
    second = (1,) * 48 + tuple(range(2, 46))
    frames = ((first, {}), (second, {"unused": -1}),
              (second[::-1], {"west": 12}), (first, {"select": -1}))
    initial = dict(east=2, west=3, select=0, unused=7)
    return 195 + _exercise(_offers, _band, initial, 7, 5, frames)


def main():
    count = _hand() + _switching() + _limits()
    initial = dict(switch=0, a=2, b=-7, c=13, gate=2, high=23, low=0, idle=-19)
    for seed in (1, 2):
        rng = Random(seed)
        for score, state in ((_plain, None), (_no_reads, {}), (_route, initial)):
            for capacity in (0, 1, 7, 19, 64):
                for k in (None, 1, 5):
                    count += _exercise(score, _post, state, k, capacity,
                                       _frames(rng, state, k))
    assert count < 80000
    return count


if __name__ == "__main__":
    main()
