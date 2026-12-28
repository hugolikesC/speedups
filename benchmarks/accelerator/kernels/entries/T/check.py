"""Small online differential checks for all four reply modes."""

from random import Random

import kernel


def direct(score, post, fields, items, k):
    if fields is None:
        row = tuple(post(score(x)) for x in items)
    else:
        row = tuple(post(score(x, fields.__getitem__)) for x in items)
    if k is None:
        return row
    return tuple(sorted(range(len(row)), key=lambda i: (-row[i], i))[:k])


def retained(stream, cap):
    assert len(stream.answers) <= cap
    assert len(stream._projection.memo) <= cap
    assert stream.paths.keys() <= stream.answers.keys()
    for f, users in stream.users.items():
        assert users <= stream.answers.keys()
        assert all(f in stream.paths[x] for x in users)
    for x, path in stream.paths.items():
        assert all(x in stream.users[f] for f in path)
    if stream.last is not None:
        assert len(stream.last) <= cap
        assert set(stream.last) == stream.members
        assert stream.members <= stream.answers.keys()
        assert len(stream.reply) <= cap
    else:
        assert stream.reply is stream.members is None
    if not cap:
        assert stream.last is stream.boundary is None


def exercise(score, post, initial, k, cap, frames, hand=None):
    fields = None if initial is None else initial.copy()
    source = None if initial is None else initial.copy()
    stream = kernel.make(score, post, source, k, cap)
    assert source == fields
    if source is not None:
        source.clear()  # An independent copy is required at construction.
    history = []
    count = 0
    for t, (items, changes) in enumerate(frames):
        before_items, before_changes = tuple(list(items)), changes.copy()
        if fields is not None:
            fields.update(changes)
        want = direct(score, post, fields, items, k)
        if hand is not None:
            assert want == hand[t]
        got = stream.apply(items, changes)
        assert items == before_items and changes == before_changes
        assert type(got) is tuple and all(type(v) is int for v in got)
        assert got == want, (t, k, cap, items, changes, got, want)
        retained(stream, cap)
        history.append((got, want, items, before_items, changes, before_changes))
        count += len(items)
    for got, want, items, before_items, changes, before_changes in history:
        assert got == want and items == before_items and changes == before_changes
    return count


def hand_checks():
    def score(x, read):
        if x == 1:
            return read("right" if read("select") else "left")
        return 2 * x

    def post(v):
        return v // 2

    fields = {"select": 0, "left": 4, "right": 5}
    tail = tuple(range(-1, -8, -1))
    base = (1, 2, 1, 3, 0) + tail
    # A branch changes its read set while its reported value stays equal.
    frames = (
        (base, {}),
        (base, {"select": 1}),
        (base, {"left": 100}),
        (base, {"right": 8}),
        ((2, 1, 3, 1, 1, 0) + tail, {}),
        ((2, 1, 3, 1, 0) + tail, {"right": 4}),
        ((3, 2, 1, 0, 1) + tail, {"right": 0}),
    )
    first = (2, 2, 2, 3, 0) + tail
    full = (first, first, first, (4, 2, 4, 3, 0) + tail,
            (2, 4, 3, 4, 4, 0) + tail, (2, 2, 3, 2, 0) + tail,
            (3, 2, 0, 0, 0) + tail)
    ranked = ((3, 0, 1), (3, 0, 1), (3, 0, 1), (0, 2, 3),
              (1, 3, 4), (2, 0, 1), (0, 1, 2))
    count = exercise(score, post, fields, None, 16, frames, full)
    count += exercise(score, post, fields, 3, 16, frames, ranked)
    count += exercise(lambda x: -x, abs, None, 4, 1,
                      [((3, -3, 1, 5), {})], [(3, 0, 1, 2)])
    return count


def mixed(x, read):
    if x % 7 == 0:
        return x
    bank = (read("mode") + x) % 5
    field = f"v{bank}"
    local = read(field)
    if local < 0:
        return local + read("tax") + read(field)
    if x % 2:
        return (local - x) // 3
    return read(f"v{(bank + 1) % 5}") + local


def rounded(v):
    return (v // 4) * 3 - 2


def repeated(x):
    return abs(x) % 5 - 3


def distinct(x):
    return -17 * x + 23


def without_reads(x, read):
    return x // 9


def edits(rng, initial, k):
    fields = None if initial is None else initial.copy()
    options = list(range(-25, 45)) + [-2**207, 2**260 + 3, -(2**130) + 1]
    items = [rng.choice(options) for _ in range(49)]
    for t in range(28):
        changes = {}
        if fields:
            names = tuple(fields)
            if t % 9 == 1:
                f = rng.choice(names)
                changes = {f: fields[f]}
            elif t % 9 == 6:
                changes = {f: rng.choice(options) for f in names}
            elif t % 9 == 3:
                changes = {"mode": fields["mode"] + 1}
            elif t % 9 not in (0, 5):
                changes = {rng.choice(names): rng.choice(options)}
            fields.update(changes)

        if t in (7, 19):
            rng.shuffle(items)
        elif t in (5, 22):
            items.insert(rng.randrange(len(items) + 1), rng.choice(options))
        elif t in (10, 26):
            del items[rng.randrange(len(items))]
        elif t == 13:
            items = [rng.choice(options) for _ in range(11)]
        elif t == 16:
            items = [rng.choice(options) for _ in range(44)]
        elif t == 24:
            items[0], items[-1] = items[-1], items[0]
        if k is None and t in (0, 14, 15, 27):
            yield (), changes
        else:
            yield tuple(items), changes


def projection_checks():
    # Alternating broad score distributions and sparse updates. Distinct
    # source keys can produce identical raw scores, including across frames.
    groups = [tuple(range(-64, 64)), tuple(range(128, 256))]
    groups.extend((n,) for n in range(80))
    groups.extend((tuple(range(160)), tuple(reversed(range(160)))))
    frames = [(xs, {}) for xs in groups]
    count = 0
    for score, step in ((distinct, 5), (repeated, 1)):
        stream = kernel.make(score, rounded, None, None, 256)
        keys = groups[0]
        got = stream.apply(keys, {})
        assert got == direct(score, rounded, None, keys, None)
        # The injective case admits only a sample. The five-value case
        # admits every raw value and reuses it across distinct keys.
        admitted = keys[::step]
        assert stream._projection.memo == {score(x): rounded(score(x)) for x in admitted}
        count += len(keys)
    for score in (repeated, distinct):
        for cap in (0, 1, 64, 256):
            count += exercise(score, rounded, None, 1, cap, frames)
    return count


def main():
    count = hand_checks() + projection_checks()
    initial = {"mode": 0, "tax": -(2**145), "v0": -1, "v1": 5,
               "v2": 3, "v3": -6, "v4": 2**188 + 1}
    for seed in (1, 2):
        rng = Random(seed)
        for score, fields in ((mixed, initial), (without_reads, {}), (distinct, None)):
            for k in (None, 4):
                for cap in (0, 1, 13, 96):
                    count += exercise(score, rounded, fields, k, cap, edits(rng, fields, k))
    assert count < 80000


if __name__ == "__main__":
    main()
