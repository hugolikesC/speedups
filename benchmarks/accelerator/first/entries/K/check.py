"""Direct positional oracle and deterministic checks of the complete job."""

from random import Random

from candidate import run


HUGE = (1 << 227) + 15


def reference(score, post, k, payload):
    initial, frames = payload
    current = dict(initial)
    answers = []
    for edits, keys in frames:
        current.update(edits)
        row = []
        for x in keys:
            raw = score(x, current.__getitem__) if initial else score(x)
            row.append(post(raw))
        if k:
            order = sorted(range(len(keys)), key=lambda i: (-row[i], i))
            answers.append(tuple(order[:k]))
        else:
            answers.append(tuple(row))
    return tuple(answers)


def check(score, post, k, payload, hand=None):
    snapshot = repr(payload)
    expected = reference(score, post, k, payload)
    if hand is not None:
        assert expected == hand
    result = run(score, post, k, payload)
    assert type(result) is tuple
    assert len(result) == len(expected)
    for i, (row, wanted) in enumerate(zip(result, expected)):
        assert type(row) is tuple and all(type(x) is int for x in row)
        assert row == wanted, (i, k, row, wanted)
    assert repr(payload) == snapshot


def identity(x):
    return x


def branch(x, read):
    if x < 0:
        return -1
    if x == 0:
        return read("right") if read("route") else read("left")
    if x == 1:
        return read("bias") + read("bias")
    return read("fixed")


def hand_checks():
    check(identity, identity, 0, ((), ()), ())
    check(branch, identity, 0, ((("fixed", 0),), ()), ())
    check(identity, identity, 0, ((), (((), ()),)), ((),))
    check(identity, identity, 2, ((), (((), (4, 7, 4)),)), ((1, 0),))
    check(identity, identity, 1, ((), (((), (-HUGE,)),)), ((0,),))
    check(branch, identity, 0, ((("bias", 1),), (((("bias", -HUGE),), (1,)),)),
          ((-2 * HUGE,),))

    initial = (("route", 0), ("left", 21), ("right", 24), ("bias", 10), ("fixed", 5))
    keys = (0, 1, 0, 2, -3)
    frames = (
        ((("left", 22),), keys),
        ((("route", 1),), keys),  # New read, unchanged displayed value.
        ((("left", 91), ("right", 24)), keys),
        ((("right", 5),), keys),
        ((("bias", 5), ("right", 29)), ()),
        ((), keys),
        ((("route", 0), ("left", 35)), keys),
    )
    expected = ((2, 2, 2, 0, -1),) * 3 + (
        (0, 2, 0, 0, -1), (), (2, 1, 2, 0, -1), (3, 1, 3, 0, -1),
    )
    check(branch, lambda y: y // 10, 0, (initial, frames), expected)
    ranked = tuple((edits, row or (1, 2)) for edits, row in frames)
    check(branch, lambda y: y // 10, 2, (initial, ranked))

    # The first frame can replace a value even if nothing changes later.
    still = (((("left", -200),), keys), ((), keys[::-1]), ((), keys))
    check(branch, identity, 0, (initial, still))
    # Every field moves, but the first key expires before it next appears.
    moving = tuple((((name, -i - 2),), keys if i % 2 else (2, -1))
                   for i, (name, _) in enumerate(initial))
    check(branch, identity, 1, (initial, (((), keys),) + moving + (((), keys),)))

    for k in (0, 1, 5, 32):
        repeated = (HUGE, -2, -1, -HUGE) * 8
        check(identity, lambda x: -x, k, ((), (((), repeated),)))
        check(lambda x: x % 2, identity, k, ((), (((), tuple(range(32))),)))
        check(lambda x: -HUGE, identity, k, ((), (((), repeated),)))


def watched(x, read):
    if x % 7 == 0:
        return x
    selector = read("a") + x
    if selector % 3 == 0:
        offset = read("b")
        return x + read("c" if offset < 0 else "d") + read("b")
    if selector % 3 == 1:
        return read("e") + read("e") + read("e") - read("f")
    return x * read("d") - read("c")


def random_job(rng, mode, n, k):
    options = (-HUGE, HUGE, -12, -2, -1, 0, 1, 5, 8, 13)
    initial = tuple((f, rng.choice(options)) for f in "abcdef") if mode else ()
    frames = []
    for t in range(n):
        if mode == 2:
            names = "abcdef"
        elif mode:
            names = rng.sample("abcdef", rng.randrange(3))
        else:
            names = ()
        edits = tuple((f, rng.choice(options)) for f in names)
        if t % 4 == 1:
            keys = frames[-1][1]
        elif t % 4 == 2:
            keys = frames[-1][1][::-1]
        else:
            length = rng.choice((k, max(1, k), 15, 16, 31, 80))
            if rng.randrange(2):
                keys = tuple(rng.choice(options) for _ in range(length))
            else:
                keys = tuple(rng.randrange(-90, 90) for _ in range(length))
        frames.append((edits, keys))
    return initial, tuple(frames)


def main():
    hand_checks()
    trials = 0
    for seed in (1, 2):
        rng = Random(seed)
        for mode in (0, 1, 2):
            score = watched if mode else lambda x: x * x - x
            for n in (1, 2, 5, 14):
                for k in (0, 1, 4, 8):
                    payload = random_job(rng, mode, n, k)
                    check(score, lambda raw: raw // 9, k, payload)
                    trials += 1
    print("Hand checks and", trials, "randomized jobs passed.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O to enable assertions.")
    main()
