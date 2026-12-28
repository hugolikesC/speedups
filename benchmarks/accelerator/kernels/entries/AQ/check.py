"""Hand examples, bounded differential checks and cache invariants."""

from random import Random

import kernel


def _check_cache(stream, state, capacity):
    table = stream._table
    assert table.fields == state
    assert len(table) <= capacity and len(table.posts) <= capacity
    if stream._items is not None:
        assert capacity and len(stream._items) <= capacity
        assert all(key in table for key in stream._items)
        assert len(stream._values) <= capacity
        assert len(stream._answer) <= capacity
    else:
        assert stream._values is stream._answer is None
    if not state:
        assert not table.groups and not table.users
        return
    owned = set()
    reverse = {}
    for signature, members in table.groups.items():
        assert members and owned.isdisjoint(members)
        owned.update(members)
        for name in signature:
            reverse.setdefault(name, set()).add(signature)
    assert owned == table.keys() and reverse == table.users
    assert not table.seen and table.members is None


def _direct(items, score, post, state, k):
    if state is None:
        values = tuple(post(score(x)) for x in items)
    else:
        values = tuple(post(score(x, state.__getitem__)) for x in items)
    if k is None:
        return values
    order = sorted(range(len(items)), key=lambda i: (-values[i], i))
    return tuple(order[:k])


def _run(score, post, initial, k, capacity, frames):
    state = None if initial is None else initial.copy()
    stream = kernel.make(score, post, initial, k, capacity)
    assert initial == state
    if initial:
        # Caller-side edits after construction must not reach the stream.
        initial[next(iter(initial))] += 123
    original = None if initial is None else initial.copy()
    saved = []
    count = 0
    for items, changes in frames:
        old_changes = changes.copy()
        old_items = tuple(list(items))
        if state is not None:
            state.update(changes)
        expected = _direct(items, score, post, state, k)
        result = stream.apply(items, changes)
        assert type(result) is tuple and all(type(x) is int for x in result)
        assert result == expected, (k, capacity, items, state, expected, result)
        _check_cache(stream, state, capacity)
        assert initial == original and old_items == items and changes == old_changes
        saved.append((result, expected, items, old_items, changes, old_changes))
        count += len(items)
    for actual, expected, items, old_items, changes, old_changes in saved:
        assert actual == expected and items == old_items and changes == old_changes
    return count


def _hand():
    def routed(x, read):
        if x < 0:
            return -x
        field = "west" if read("route") % 2 else "east"
        return x + (read(field) + read(field)) // 2

    def band(value):
        return value // 5

    initial = {"route": 0, "east": 12, "west": 21, "idle": 0}
    items = (2, 3, 2, 4, 0, -18)
    full = kernel.make(routed, band, initial, None, 6)
    ranked = kernel.make(routed, band, initial, 3, 6)
    before = full.apply(items, {})
    winners = ranked.apply(items, {})
    assert before == (2, 3, 2, 3, 2, 3) and winners == (1, 3, 5)
    assert full._table.groups == {
        frozenset(("route", "east")): {0, 2, 3, 4},
        frozenset(): {-18},
    }
    changes = {"west": 21, "idle": 10, "route": 0}
    assert full.apply(items, changes) == before
    assert ranked.apply(items, changes) == winners
    changes = {"east": 400, "route": 1, "idle": 11}
    assert full.apply(items, changes) == (4, 4, 4, 5, 4, 3)
    assert ranked.apply(items, changes) == (3, 0, 1)
    assert full._table.groups == {
        frozenset(("route", "west")): {0, 2, 3, 4},
        frozenset(): {-18},
    }
    changes = {"east": 0, "west": 22}
    assert full.apply(items, changes) == (4, 5, 4, 5, 4, 3)
    assert ranked.apply(items, changes) == (1, 3, 0)
    assert before == (2, 3, 2, 3, 2, 3) and winners == (1, 3, 5)
    plain = kernel.make(lambda x: x * x - 5, lambda value: value // 2,
                        None, 3, 1)
    assert plain.apply((-1, 2, 2, 0, -3), {}) == (4, 1, 2)
    return len(items) * 8 + 5


def _watched(x, read):
    if x % 7 == 0:
        return -x
    route = "r" + str(x % 2)
    side = (read(route) + x) % 3
    field = "f" + str(side)
    value = read(field) + read(field)
    if read(field) % 2:
        value += read("offset")
    return x + read(route) - value


def _plain(x):
    return x * x - 19


def _constant_fields(x, read):
    return _plain(x)


def _post(x):
    return x // 9 - 11


def _frames(rng, initial, k):
    low = k or 0
    huge = 2**211 + 5
    pool = tuple(range(-11, 12)) + (huge, -huge, huge + 1, 2**443)
    fields = dict(initial or {})
    items = ()
    for step in range(16):
        if step in (1, 2, 3, 4):
            pass
        elif step in (5, 12):
            items = items[::-1]
        elif step in (6, 10):
            items = (huge,) * low
        elif step in (7, 11):
            items = (0,) * (low + 3)
        elif step in (0, 8):
            items = tuple(rng.choice(pool) for _ in range(40))
        else:
            items = tuple(rng.choice(pool) for _ in range(rng.randint(low, 55)))
        changes = {}
        if fields:
            if step in (1, 11):
                changes = {"r0": fields["r0"], "idle": fields["idle"] + 1}
            elif step in (2, 8, 12):
                changes = {"r1": fields["r1"] + 1}
            elif step in (3, 6, 13):
                changes = {name: rng.choice(pool) for name in fields}
            elif step in (4, 7):
                changes = {"f0": fields["f0"] - 1, "offset": -huge}
            elif step > 8:
                changes = {rng.choice(tuple(fields)): rng.choice(pool)}
            fields.update(changes)
        yield items, changes


def main():
    count = _hand()
    watched = {"r0": 3, "r1": 2, "f0": 4, "f1": 7, "f2": 9,
               "idle": -1, "offset": 3}
    for seed in (1, 2):
        rng = Random(seed)
        for score, template in ((_plain, None), (_constant_fields, {}),
                                (_watched, watched)):
            for k in (None, 1, 3, 11):
                for capacity in (0, 1, 5, 22, 64, 2**90):
                    initial = None if template is None else template.copy()
                    frames = _frames(rng, template, k)
                    count += _run(score, _post, initial, k, capacity, frames)
    assert count < 80000
    print("PASS", count, "items")


if __name__ == "__main__":
    main()
