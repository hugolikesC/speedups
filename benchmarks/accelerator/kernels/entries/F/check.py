"""Bounded differential checks for the online processor."""

from random import Random

import kernel


BIG = 1 << 173
NAMES = ("a", "b", "c", "d", "e", "f")


def plain(x):
    return x if x % 5 == 0 else x % 17 - 11


def watched(x, read):
    if x % 7 == 0:
        return x
    name = NAMES[x % len(NAMES)]
    local = read(name)
    if local % 3 == 0:
        return x + read(name)
    target = "left" if (x + read("gate")) % 2 else "right"
    return read(target) - read(name) + x % 9


def post(value):
    return -(value // 4)


def require(ok, detail):
    if not ok:
        raise AssertionError(detail)


def direct(rule, finish, fields, items, k):
    if fields is None:
        values = tuple(finish(rule(x)) for x in items)
    else:
        values = tuple(finish(rule(x, fields.__getitem__)) for x in items)
    if k is None:
        return values
    return tuple(sorted(range(len(items)), key=lambda i: (-values[i], i))[:k])


def replay(rule, finish, initial, k, capacity, frames):
    state = None if initial is None else initial.copy()
    supplied = None if state is None else state.copy()
    engine = kernel.make(rule, finish, supplied, k, capacity)
    require(supplied == state, "constructor modified input")
    if supplied is not None:
        supplied.clear()  # The engine must own an independent copy.
    saved = []
    total = 0
    for number, (items, changes) in enumerate(frames):
        before = list(items), changes.copy()
        if state is not None:
            state.update(changes)
        want = direct(rule, finish, state, items, k)
        got = engine.apply(items, changes)
        tag = (capacity, k, number)
        require(type(got) is tuple and all(type(x) is int for x in got), ("types", tag))
        require(got == want, ("live", tag, got, want))
        require((list(items), changes) == before, ("input", tag))
        saved.append((got, want, items, changes, before))
        total += len(items)
    for got, want, items, changes, before in saved:
        require(got == want and (list(items), changes) == before, "retained data changed")
    return total


def hand():
    def score(x, read):
        return x + read("minus" if x < 0 else "plus")

    def half(x):
        return x // 2

    items = (-3, -3, 2, 1, 3)
    fields = {"minus": -9, "plus": 0}
    first = kernel.make(score, half, fields, None, 5)
    second = kernel.make(score, half, fields, 3, 5)
    saved = []
    for edit, expected, positions in (
        ({"minus": 1}, (-1, -1, 1, 0, 1), (2, 4, 3)),
        ({"minus": 5}, (1, 1, 1, 0, 1), (0, 1, 2)),
        ({"plus": 3}, (1, 1, 2, 2, 3), (4, 2, 3)),
    ):
        values = first.apply(items, edit)
        ranking = second.apply(items, edit)
        require(values == expected and ranking == positions, "hand calculation")
        saved.append((values, expected, ranking, positions))
    require(fields == {"minus": -9, "plus": 0}, "field ownership")
    require(all(v == a and r == b for v, a, r, b in saved), "saved hand answers")
    return 30


def start():
    return dict(zip(NAMES, (0, 1, 2, -3, 8, 9)), gate=0, left=BIG, right=-BIG)


def random_checks():
    rng = Random(1)
    total = 0
    for capacity in (0, 1, 7, 32, 127):
        for k in (None, 1, 5):
            for initial, rule in ((None, plain), ({}, lambda x, read: plain(x)), (start(), watched)):
                state = initial.copy() if initial else {}
                frames = []
                prior = tuple(range(-6, 9))
                for step in range(24):
                    mode = step % 6
                    if mode == 0:
                        items = prior
                    elif mode == 1:
                        items = prior[::-1]
                    elif mode == 2:
                        items = () if k is None else (-BIG, BIG, -1, -2, -BIG)
                    else:
                        n = rng.randrange(k or 0, 39)
                        pool = (BIG, -BIG, 0, -1, -2) if mode == 3 else tuple(range(-21, 23))
                        items = tuple(rng.choice(pool) for _ in range(n))
                    edit = {}
                    if state:
                        name = rng.choice(tuple(state))
                        if step % 8 == 4:
                            edit = {f: rng.randrange(-11, 12) for f in state}
                        elif step % 8 == 5:
                            edit = {name: state[name]}
                        elif step % 8:
                            edit = {name: rng.choice((BIG, -BIG, rng.randrange(-9, 10)))}
                        state.update(edit)
                    frames.append((items, edit))
                    prior = items
                total += replay(rule, post, initial, k, capacity, frames)
    return total


def alternating():
    rng = Random(2)
    total = 0
    for reverse in (False, True):
        for k in (None, 3):
            for capacity in (0, 1, 48):
                frames = []
                small = (1, 2, 1, -3, 4, 6, 0, 2)
                large = tuple(rng.randrange(-10, 11) for _ in range(257))
                for step in range(4):
                    n = 313 if reverse else 9
                    unique = tuple(range(1000 + step * n, 1000 + (step + 1) * n))
                    frames.append((small if reverse else large, {"b": step}))
                    frames.append((unique, {"gate": step + 1, "left": -BIG + step}))
                frames.append((large[::-1] if not reverse else small[::-1], {}))
                total += replay(watched, post, start(), k, capacity, frames)
    return total


def switching():
    order = tuple(range(24)) * 2
    frames = [
        (order, {}),
        (order, {"b": 1}),
        (order, {"b": 3}),
        (order, {"gate": 1}),
        ((), {"b": 4, "right": -23}),
        (order, {}),
        (order, {"gate": 2}),
        (order[4:] + (101, 102, 103), {"a": 1}),
        (order, {"f": 3}),
        (order, {"right": 21}),
        (order, {"left": 18}),
        (order, {"gate": 1}),
    ]
    total = replay(watched, post, start(), None, 48, frames)
    ranked = [(xs, edit) for xs, edit in frames if xs]
    for k in (1, 2, 8, 45):
        total += replay(watched, post, start(), k, 48, ranked)
    return total


def late_promotion():
    # A cold, unique order, two short interruptions, then a reorder after
    # deferred edits. Later changes cross the ranking boundary in both ways.
    rows = tuple(range(-64, 64))
    shifted = rows[27:] + rows[:27]
    frames = [
        (rows, {}),
        ((8, 8, 7, -3, 4), {"gate": 1}),
        ((301, 302, 303, 304), {"left": 5}),
        (shifted, {}),
        (shifted, {"b": 3}),
        (shifted, {"b": 4, "gate": 0}),
        (shifted, {"right": BIG + 1}),
        (shifted[:100] + (110, 111, 112), {"a": 7}),
        (rows, {"left": BIG - 1}),
    ]
    return sum(replay(watched, post, start(), k, BIG, frames) for k in (None, 4))


if __name__ == "__main__":
    counts = hand(), random_checks(), alternating(), switching(), late_promotion()
    require(sum(counts) < 80000, "item budget")
    print("ok", counts, "total input positions", sum(counts))
