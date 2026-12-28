"""Small differential and retention checks. All callbacks are deterministic."""

from random import Random

import kernel


BIG = 1 << 257
POOL = (-1, -2, 0, 1, 4, 5, BIG, -BIG, BIG + 9, 2 * BIG + 17, -(1 << 619))


def plain(x):
    return x * x - 11 * x - 19


def empty_watch(x, read):
    return x - 10


def watch(x, read):
    if x % 7 == 0:
        return x
    name = str((read("gate") + x) % 7)
    value = read(name)
    if value < 0:
        return x + read("left") - read(name)
    if value == 0:
        return read("right")
    return value + read(str((x - value) % 7)) - x


def band(x):
    return x // 5


def expected(score, post, fields, items, k):
    if fields is None:
        values = tuple(post(score(x)) for x in items)
    else:
        values = tuple(post(score(x, fields.__getitem__)) for x in items)
    if k is None:
        return values
    return tuple(sorted(range(len(items)), key=lambda i: (-values[i], i))[:k])


def retained(stream, fields, limit, score, post):
    table = stream.sources
    assert table.fields == fields
    assert table.current == [None]
    assert table.retired.isdisjoint(table)
    keys = set(table).union(table.retired)
    assert len(keys) <= limit and len(stream.posts) <= limit
    for readers in table.readers.values():
        assert readers <= keys
    if stream.previous is not None:
        assert limit > 0 and len(stream.previous) <= limit
        assert len(stream.values) <= limit and len(stream.answer) <= limit
        assert set(stream.previous) <= table.keys()
    else:
        assert stream.values is stream.answer is None
    for key, value in table.items():
        assert expected(score, post, fields, (key,), None) == (value,)
    for raw, value in stream.posts.items():
        assert value == post(raw)


def exercise(score, post, initial, k, limit, frames):
    supplied = None if initial is None else initial.copy()
    state = None if initial is None else initial.copy()
    stream = kernel.make(score, post, supplied, k, limit)
    assert supplied == initial
    if supplied is not None:
        # The engine must have taken a private snapshot, even for {}.
        supplied.clear()
        supplied["caller_only"] = -1
    saved = []
    for items, changes in frames:
        before = tuple(list(items)), changes.copy()
        if state is not None:
            state.update(changes)
        want = expected(score, post, state, items, k)
        got = stream.apply(items, changes)
        assert type(got) is tuple and all(type(x) is int for x in got)
        assert got == want, (k, limit, len(saved), got, want)
        assert (items, changes) == before
        if supplied is not None:
            assert supplied == {"caller_only": -1}
        retained(stream, state, limit, score, post)
        saved.append((got, want, items, changes, before))
    for got, want, items, changes, before in saved:
        assert got == want and (items, changes) == before
    return tuple(entry[0] for entry in saved)


def hand():
    def choose(x, read):
        if x == 0:
            return -3
        if x % 2 == read("gate"):
            return read("left") + read("left") + x
        return read("right") - x

    items = (0, 1, 2, 1, -1, 4)
    initial = {"gate": 0, "left": 4, "right": 10}
    frames = [(items, {}), (items, {"gate": 1}), (items, {"right": -8}),
              (items, {"left": 0, "gate": 0}), (items, {"left": 0})]
    replies = exercise(choose, lambda x: x // 2, initial, None, 6, frames)
    assert replies[:2] == ((-2, 4, 5, 4, 5, 6), (-2, 4, 4, 4, 3, 3))
    ranks = exercise(choose, lambda x: x // 2, initial, 3, 6, frames)
    assert ranks[:2] == ((5, 2, 4), (1, 2, 3))
    return 2 * sum(len(items) for items, changes in frames)


def random_frames(rng, initial, k):
    state = None if initial is None else initial.copy()
    frames = []
    for f in range(32):
        if f % 8 == 7:
            items = tuple(list(frames[-1][0]))
        elif f % 8 == 5:
            items = frames[-1][0][::-1]
        elif f % 8 == 6:
            items = (rng.choice(POOL),) * (k or 1)
        elif f % 8 == 1:
            items = (1,) * (k or 0)
        else:
            items = tuple(rng.choice(POOL) if rng.randrange(3) else rng.randrange(-32, 48)
                          for _ in range(rng.randint(k or 0, 53)))
        changes = {}
        if state:
            if f % 8 == 0:
                changes = {name: rng.choice(POOL) for name in state}
            elif f % 8 == 2:
                changes = dict(state)
            elif f % 8 in (1, 3, 4):
                changes = {rng.choice(tuple(state)): rng.choice(POOL)}
            elif f % 8 == 5:
                changes = {"gate": state["gate"] + 1, "right": rng.choice(POOL)}
            state.update(changes)
        frames.append((items, changes))
    return frames


def phases(initial):
    # First change nearly all keys alone, then make broad field edits.
    frames = []
    for i in range(7):
        items = tuple(range(i * 80, i * 80 + 60)) + (0, -1, 5, 9, i * 80 + 23)
        changes = {} if i < 3 else {name: i - j for j, name in enumerate(initial)}
        frames.append((items, changes))
    for j in range(6):
        at = 3 * j
        items = items[:at] + (BIG + j,) + items[at + 1:]
        frames.append((items, {str(j): j * 3 - 4}))
    frames.extend((tuple(list(items)), {}) for _ in range(5))
    frames.append((items, {"5": 11}))
    frames.append((items, {"gate": -BIG}))
    return frames


def main():
    count = hand()
    rng = Random(73)
    fields = {"gate": 0, "left": 12, "right": -10, **{str(i): i - 3 for i in range(7)}}
    for score, initial in ((plain, None), (empty_watch, {}), (watch, fields)):
        for k in (None, 1, 6):
            frames = random_frames(rng, initial, k)
            for limit in (0, 1, 11, 128):
                exercise(score, band, initial, k, limit, frames)
                count += sum(len(items) for items, _ in frames)
    for score, initial in ((plain, None), (watch, fields)):
        frames = [(items, changes if initial else {}) for items, changes in phases(fields)]
        for k in (None, 8):
            for limit in (32, 128):
                exercise(score, band, initial, k, limit, frames)
                count += sum(len(items) for items, _ in frames)
    # Sparse detection probes are all new but the interior is mostly cached.
    items = tuple(range(64))
    mixed = tuple(-x - 1 if x in (0, 32, 63) else x for x in items)
    exercise(watch, band, fields, 8, 96,
             [(items, {}), (mixed, {}), (mixed, {"gate": 2}), (mixed, {})])
    count += 256
    # The heap path must preserve ascending positions for tied cutoff scores.
    items = tuple((i * 17) % 13 - 6 for i in range(2048))
    for initial, score in ((None, plain), (fields, watch)):
        exercise(score, band, initial, 7, 1, [(items, {}), (items[::-1], {})])
        count += 2 * len(items)
    assert count < 80000


if __name__ == "__main__":
    main()
