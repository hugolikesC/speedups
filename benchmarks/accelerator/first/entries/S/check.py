"""Differential checks using each occurrence and an explicit ordering key."""

from random import Random

from candidate import run


BIG = 1 << 197
FIELDS = (("gate", 0), ("a", 7), ("b", 7), ("extra", -9), ("unused", 3))


def direct(score, post, k, payload):
    initial, frames = payload
    fields = dict(initial)
    replies = []
    for changes, items in frames:
        fields.update(changes)
        values = []
        for item in items:
            raw = score(item, lambda name: fields[name]) if initial else score(item)
            values.append(post(raw))
        if k:
            rows = sorted(enumerate(values), key=lambda row: (-row[1], row[0]))
            replies.append(tuple(index for index, _ in rows[:k]))
        else:
            replies.append(tuple(values))
    return tuple(replies)


def check(score, post, payload, ranks, expected=None):
    total = 0
    for k in ranks:
        want = direct(score, post, k, payload)
        got = run(score, post, k, payload)
        if expected is not None and want != expected:
            raise AssertionError(("hand", k, want, expected))
        if type(got) is not tuple or len(got) != len(want):
            raise AssertionError(("frames", k))
        for i, (a, b) in enumerate(zip(got, want)):
            if type(a) is not tuple or any(type(v) is not int for v in a) or a != b:
                raise AssertionError(("reply", i, k, a[:12], b[:12]))
        total += len(got)
    return total


def watch(x, read):
    if x % 5 == 0:
        return x
    field = "a" if (x + read("gate")) % 2 else "b"
    rate = read(field)
    if rate < 0:
        return read("extra") - x * rate
    return x + rate + read(field)


def project(x):
    return -(x // 4) if x % 7 == 0 else x % 5 - 3


def hand():
    total = check(int, int, ((), ()), (0, 1), ())
    total += check(watch, project, (FIELDS, ()), (0,), ())
    total += check(int, int, ((), (((), (4, 7, 4)),)), (2,), ((1, 0),))
    total += check(int, int, ((), (((), ()), ((), (-BIG,)), ((), ()))), (0,),
                   ((), (-BIG,), ()))
    frames = (((), (1,)), ((("gate", 1),), (1,)), ((("b", -3),), (1,)),
              ((("extra", 1),), ()), ((), (1,)), ((("a", -5),), (1,)))
    total += check(watch, int, (FIELDS, frames), (0,),
                   ((15,), (15,), (-6,), (), (4,), (4,)))
    repeated = (9, -2, 9, -1) * 32
    total += check(int, lambda x: -BIG, ((), (((), repeated),)), (4,), ((0, 1, 2, 3),))
    return total


def transitions():
    fresh = tuple(range(192))
    shifted = tuple(x + 7000 for x in fresh)
    few = (-BIG, -2, -1, BIG, 0, 2, 9) * 28
    stream = (fresh, shifted, shifted, shifted[:-1] + (3,), shifted[::-1], few,
              few[1:] + few[:1], (BIG,) * 192, fresh, (1, -1, 2, 3), fresh,
              fresh[1:] + (192,), fresh[2:] + (192, 193), shifted,
              fresh[:-3] + (1, 0, -1), shifted, tuple(range(31)), tuple(range(32)))
    frames = tuple(((), items) for items in stream)
    total = check(lambda x: x % 7, project, ((), frames), (0, 1, 2, 3, 4))
    total += check(int, project, ((), frames), (0, 4))
    edits = ((), (("gate", 1),), (("b", -4),), (("extra", 20),),
             (("unused", 10),), (("gate", 0), ("a", BIG)), (("a", BIG),))
    total += check(watch, project, (FIELDS, tuple((e, few) for e in edits)),
                   (0, 1, 4, 30, len(few)))
    # A regular sample sees only zeros despite thousands of distinct keys.
    misleading = tuple(i if 4 <= i < 6140 and i % 4 else 0 for i in range(6144))
    total += check(int, int, ((), (((), misleading),)), (0, 3))
    # A burst of novel keys follows repeated endpoints and a misleading sample.
    burst = tuple(i if 4 <= i < 380 and i % 16 != 4 else 0 for i in range(384))
    collisions = tuple(i * ((1 << 61) - 1) for i in range(-5, 7)) * 32
    phases = (burst, tuple(range(384)), collisions, collisions[::-1], fresh)
    total += check(int, int, ((), tuple(((), row) for row in phases)), (0, 1, 4, 51))
    total += check(watch, project, (FIELDS, tuple(((), row) for row in phases)), (0, 2))
    return total


def random_job(seed, watching):
    rng = Random(seed)
    pool = (-BIG, BIG, -1, -2, 0, 1, 4, 7, 8)
    items = pool
    frames = []
    for t in range(32):
        edits = ()
        if watching and t % 3:
            edits = tuple((name, rng.choice(pool)) for name, _ in rng.sample(FIELDS, t % 6))
        n = rng.choice((9, 23, 24, 33, 95, 96, 127, 192))
        if t % 5 == 0:
            items = tuple(rng.randrange(-10000, 10000) for _ in range(n))
        elif t % 5 == 1:
            items = items[:-2] + (BIG, -1)
        elif t % 5 == 2:
            items = tuple(rng.choice(pool) for _ in range(n))
        elif t % 5 == 3:
            items = tuple(rng.sample(items, len(items)))
        frames.append((edits, items))
    return (FIELDS if watching else ()), tuple(frames)


def main():
    total = hand() + transitions()
    for seed in (1, 2, 3):
        for watched in (False, True):
            payload = random_job(seed, watched)
            total += check(watch if watched else int, project, payload, (0, 1, 3, 8))
    print("PASS", total, "frame replies compared with full evaluation")


if __name__ == "__main__":
    main()
