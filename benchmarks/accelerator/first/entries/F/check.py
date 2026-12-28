"""Independent full recomputation, boundary cases and seeded comparisons."""

from random import Random

import candidate


BIG = (1 << 181) + 71
NAMES = ("wood", "ink", "tile", "glass", "paper", "cloth")
FIELDS = tuple(zip(NAMES, (2, -1, 0, BIG, -BIG, 4))) + (
    ("switch", 1), ("left", -4), ("right", 13),
)


def identity(x):
    return x


def plain(x):
    return x % 9 if -100 <= x < 100 else x


def watched(x, read):
    if x % 9 == 0:
        return x
    name = NAMES[x % len(NAMES)]
    value = read(name)
    if value % 3 == 0:
        return x % 17 + read(name)
    field = "left" if (x + read("switch")) % 2 else "right"
    return value - read(field) + x % 5


def finish(x):
    return -(x // 4)


def direct(score, post, k, payload):
    initial, frames = payload
    fields = dict(initial)
    answers = []
    for changes, items in frames:
        fields.update(changes)
        values = []
        for item in items:
            raw = score(item, fields.__getitem__) if initial else score(item)
            values.append(post(raw))
        if k:
            ordered = sorted(range(len(items)), key=lambda i: (-values[i], i))
            answers.append(tuple(ordered[:k]))
        else:
            answers.append(tuple(values))
    return tuple(answers)


def compare(score, post, k, payload, expected=None):
    before = repr(payload)
    want = direct(score, post, k, payload)
    if expected is not None and want != expected:
        raise AssertionError(("hand calculation", want, expected))
    got = candidate.run(score, post, k, payload)
    if type(got) is not tuple or any(
        type(row) is not tuple or any(type(x) is not int for x in row) for row in got
    ):
        raise AssertionError("reply types")
    if got != want or before != repr(payload):
        raise AssertionError((k, payload, want, got))
    return sum(len(xs) for _, xs in payload[1])


def small():
    total = compare(identity, identity, 2, ((), (((), (4, 7, 4)),)), ((1, 0),))
    for fields, rule in (((), plain), (FIELDS, watched)):
        total += compare(rule, finish, 0, (fields, ()), ())
        total += compare(rule, finish, 0, (fields, (((), ()),)), ((),))
        for k in (0, 1):
            total += compare(rule, finish, k, (fields, (((), (-BIG,)),)))
    frames = (((("ink", BIG),), ()), ((), (1, 1)), ((("ink", 0),), ()), ((), (1,)))
    return total + compare(watched, finish, 0, (FIELDS, frames))


def boundary():
    def route(x, read):
        if x == 0:
            return read("top")
        if x == 1:
            return read("right" if read("switch") else "left")
        return x // 2

    fields = (("top", 100), ("switch", 0), ("left", -2), ("right", -3))
    items = (0, 1, 1, 2, 5, 5, 4, -8)
    frames = (
        ((), items),
        ((("left", -3),), items),
        ((("switch", 1),), items),  # same value, different dependency
        ((("left", BIG),), items),
        ((("right", 2),), items),  # ties the cutoff at earlier positions
        ((("top", -3),), items),
        ((("right", -3),), items),
        ((("switch", 0),), items),
        ((("switch", 0),), items[::-1]),
    )
    expected = ((0, 4),) * 4 + ((0, 1), (1, 2), (4, 5), (1, 2), (5, 6))
    total = compare(route, identity, 2, (fields, frames), expected)
    return total + compare(route, identity, 0, (fields, frames))


def layouts():
    # The first 256 positions contain 64 distinct keys and eight raw scores.
    grid = tuple(range(64)) * 4
    groups = ((), (((), grid), ((), grid[::-1]), ((), (1, 66, 2, 74, 3))))
    total = compare(lambda x: x % 8, finish, 0, groups)
    total += compare(lambda x: x % 8, finish, 4, groups)
    first = tuple(range(-96, 96))
    fresh = tuple(range(1000, 1192))
    tied = (2, BIG, BIG, -BIG, 3, 1) * 32
    frames = tuple(((), xs) for xs in (
        first, first, first[30:] + first[:30], first[::-1], fresh, fresh[::-1],
        tied, (BIG,) * 192, tied[::-1], first,
    ))
    total += sum(compare(plain, finish, k, ((), frames)) for k in (0, 1, 5, 192))
    # A tracked order, a changed subset, an unrelated order, then fresh edits.
    edits = (
        ((), first), ((("ink", 0),), first), ((("right", -1),), first[10:]),
        ((("switch", 0),), first), ((("wood", 5),), fresh), ((), fresh[::-1]),
        ((("glass", 3),), first), ((("paper", 1),), first),
    )
    total += sum(compare(watched, finish, k, (FIELDS, edits)) for k in (0, 4))
    # Changes on empty frames still invalidate scores for the next batch.
    with_gap = edits[:2] + (((("ink", 8),), ()), ((), first), ((), fresh[:3]))
    return total + compare(watched, finish, 0, (FIELDS, with_gap))


def randomized():
    total = 0
    for seed, fields, rule in ((1, (), plain), (2, FIELDS, watched)):
        rng = Random(seed)
        for k in (0, 1, 3, 9):
            for _ in range(10):
                state = dict(fields)
                prior = tuple(range(-20, 21))
                frames = []
                for _ in range(12):
                    mode = rng.randrange(7)
                    n = rng.randrange(k, 100)
                    if mode == 0:
                        items = prior
                    elif mode == 1:
                        items = prior[::-1]
                    elif mode == 2:
                        items = (BIG,) * n
                    elif mode == 3:
                        items = () if not k else tuple(range(k))
                    else:
                        pool = (-BIG, BIG, 0, -1, 1) if mode == 4 else range(-71, 92)
                        items = tuple(rng.choice(pool) for _ in range(n))
                    changes = []
                    if fields:
                        count = rng.choice((0, 1, 1, 2, len(fields)))
                        for name in rng.sample(tuple(state), count):
                            value = rng.choice((state[name], BIG, -BIG, rng.randint(-9, 9)))
                            changes.append((name, value))
                        state.update(changes)
                    frames.append((tuple(changes), items))
                    prior = items
                total += compare(rule, finish, k, (fields, tuple(frames)))
    return total


if __name__ == "__main__":
    counts = small(), boundary(), layouts(), randomized()
    print("ok", counts, "input positions", sum(counts))
