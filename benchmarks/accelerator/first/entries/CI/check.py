"""Independent full recomputation and stable positional ranking."""

from random import Random

from candidate import run


BIG = 1 << 300
FIELDS = (("mode", 0), ("bias", -3), ("odd", 5), ("even", -2))


def identity(x):
    return x


def watched(x, read):
    if x % 11 == 0:
        return -x
    if not read("mode"):
        return x % 13 + read("bias")
    field = "odd" if (x + read("mode")) % 2 else "even"
    if read(field) < 0:
        return (x % 17) * read(field)
    return (1 + read(field)) * x + read("bias")


def fold(x):
    return abs(x) % 19 - 10


def reference(score, post, k, payload):
    initial, frames = payload
    fields = dict(initial)
    replies = []
    for changes, items in frames:
        for name, value in changes:
            fields[name] = value
        values = []
        for x in items:
            raw = score(x, fields.__getitem__) if initial else score(x)
            values.append(post(raw))
        if k:
            order = sorted(range(len(items)), key=lambda i: (-values[i], i))
            replies.append(tuple(order[:k]))
        else:
            replies.append(tuple(values))
    return tuple(replies)


def compare(score, post, payload, sizes):
    saved = []
    for k in sizes:
        expect = reference(score, post, k, payload)
        result = run(score, post, k, payload)
        assert type(result) is tuple and len(result) == len(expect)
        for i, reply in enumerate(result):
            assert type(reply) is tuple and all(type(x) is int for x in reply)
            assert reply == expect[i], (k, i, reply[:12], expect[i][:12])
        saved.append((result, expect))
    for result, expect in saved:
        assert result == expect
    return len(saved)


def plain(*batches):
    return (), tuple(((), row) for row in batches)


def fixed():
    count = compare(identity, identity, plain(), (0, 1))
    count += compare(watched, fold, (FIELDS, ()), (0, 1))
    count += compare(identity, fold, plain((), (), (1,), ()), (0,))
    count += compare(identity, identity, plain((4, 7, 4)), (0, 1, 2, 3))
    count += compare(watched, identity, (FIELDS, (
        ((("bias", BIG),), ()), ((), (2,)), ((), ()), ((), (-4, 2)),
    )), (0,))
    count += compare(watched, identity, (FIELDS, (
        ((), (-BIG,)), ((("mode", 1),), (-BIG,)), ((), (BIG,)),
    )), (0, 1))

    # Late ties, a higher challenger, equal maxima and a strictly rising tail.
    edge = (-9, 12, 12, 7, 7, 6) + (-8,) * 26 + (7,) * 72
    rows = (edge, edge + (25, 12, -12), (9,) * 8 + (2, 9) * 70,
            tuple(range(130)), (BIG,) * 131, (-BIG, BIG) * 65)
    count += compare(identity, identity, plain(*rows), (0, 1, 2, 4, 8, 12, 13, 104))
    count += compare(identity, lambda x: -BIG, plain(*rows), (0, 2, 82))

    # Unequal lengths, a change just beyond the sample and a stale raw vector.
    ordered = tuple(range(300))
    shifted = tuple(i + 17 for i in ordered)
    revisions = plain(ordered, shifted, shifted, shifted[:-1] + (0,),
                      shifted[:48] + ordered[48:], ordered[:201], ordered, shifted)
    count += compare(lambda x: x % 17, fold, revisions, (0, 1, 5, 31, 201))

    # Both cache capacities can be exceeded after a repetitive prefix.
    wide = tuple(range(1200))
    rep = (-1, 3) * 24 + wide + (-1, 3)
    count += compare(lambda x: x if x >= 48 else x % 3, fold,
                     plain(wide, rep, wide, rep[::-1]), (0, 7, 1200))
    collision = tuple(i * ((1 << 61) - 1) for i in range(-60, 60))
    count += compare(identity, identity, plain((0, 2) * 24 + collision, collision),
                     (0, 1, 5, 120))

    # Key reuse across no-ops, changing read sets and an intervening layout.
    hot = tuple(range(-8, 8)) * 16
    watch = (FIELDS, (
        ((), hot), ((), hot[::-1]), ((("odd", 9),), hot),
        ((("mode", 1),), hot), ((("even", BIG),), ordered),
        ((("bias", -BIG),), ordered), ((), hot), ((), hot),
        ((("mode", 0), ("bias", 2)), hot), ((), (1,) * 256),
        ((("mode", 2),), ordered), ((("mode", 2),), ordered),
        ((), ordered[:230]), ((("odd", -5),), hot),
    ))
    for post in (identity, fold):
        count += compare(watched, post, watch, (0, 1, 2, 8, 31, 230))
    return count


def randomized(seed):
    rng = Random(seed)
    count = 0
    for initial in ((), FIELDS):
        for _ in range(18):
            n = rng.choice((1, 18, 47, 64, 95, 96, 128, 255, 256, 768))
            frames = []
            row = ()
            for _ in range(6):
                changes = tuple((name, rng.randrange(-3, 4)) for name, _ in initial
                                if rng.randrange(4) == 0)
                if not row or rng.randrange(3) == 0:
                    bound = rng.choice((2, 14, 100_000))
                    row = tuple(rng.randrange(-bound, bound) for _ in range(n))
                elif rng.randrange(2):
                    i = rng.randrange(n)
                    row = row[:i] + (rng.choice((BIG, 0, -1, -BIG)),) + row[i + 1:]
                frames.append((changes, row))
            score = watched if initial else rng.choice((identity, fold))
            post = rng.choice((fold, identity))
            sizes = (0, 1, min(n, 7), rng.randint(1, n))
            count += compare(score, post, (initial, tuple(frames)), sizes)
    return count


if __name__ == "__main__":
    total = fixed() + sum(randomized(seed) for seed in (13, 47, 251))
    print(total, "differential checks passed")
