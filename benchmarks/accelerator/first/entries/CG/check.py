"""Position-by-position differential checks for candidate.run."""

from random import Random

from candidate import run


def direct(score, post, k, payload):
    initial, frames = payload
    state = dict(initial)
    answers = []
    for changes, items in frames:
        state.update(changes)
        row = []
        for x in items:
            base = score(x, state.__getitem__) if initial else score(x)
            row.append(post(base))
        if k:
            ranking = sorted(range(len(row)), key=lambda i: (-row[i], i))
            answers.append(tuple(ranking[:k]))
        else:
            answers.append(tuple(row))
    return tuple(answers)


def check(score, post, k, payload):
    before = repr(payload)
    expected = direct(score, post, k, payload)
    answer = run(score, post, k, payload)
    assert type(answer) is tuple and len(answer) == len(expected)
    for i, (row, want) in enumerate(zip(answer, expected)):
        assert type(row) is tuple and all(type(v) is int for v in row)
        assert row == want, (i, k, row, want)
    assert repr(payload) == before
    return answer


def identity(x):
    return x


def choose(x, read):
    if x % 7 == 0:
        return x
    side = "a" if read("gate") % 2 else "b"
    if read(side) < 0:
        return read(side) - read("extra") + x
    return read(side) + x


def hand():
    assert check(identity, identity, 0, ((), ())) == ()
    assert check(choose, abs, 3, ((("gate", 0),), ())) == ()
    assert check(identity, identity, 2, ((), (((), (4, 7, 4)),))) == ((1, 0),)
    assert check(identity, identity, 0, ((), (((), ()),))) == ((),)
    large = 1 << 601
    fields = (("v", -large),)
    get = lambda x, read: x + read("v")
    assert check(get, abs, 0, (fields, (((("v", 2),), (-3,)),))) == ((1,),)
    sheet = (-large, -1, 0, 1, large) * 20
    one = (fields, (((), sheet), ((("v", large),), sheet), ((), sheet)))
    for k in (0, 1, 4, len(sheet)):
        check(get, abs, k, one)

    fields = (("gate", 1), ("a", 5), ("b", 5), ("extra", 10), ("unused", 8))
    items = (1, 2, 7, -3) * 20
    updates = ((), (("unused", 0),), (("gate", 2),), (("a", -80),),
               (("b", -2),), (("extra", -10),), (("gate", 1), ("a", 2)),
               (("b", 20), ("a", 2)), (("gate", 0),))
    frames = tuple((changes, items) for changes in updates)
    for k in (0, 1, 5, 60):
        check(choose, identity, k, (fields, frames))
        check(choose, lambda v: v // 10, k, (fields, frames))
    check(choose, abs, 0, (fields, (((), items), ((("a", 20),), ()), ((), items))))


def transitions():
    # The maximum occurs exactly k times, then k - 1 times.
    top = (-1,) * 35 + (0,) + (-2,) * 57 + (0, -4, 0)
    close = top[:-1] + (-4,)
    ties = check(identity, identity, 3, ((), (((), top), ((), close))))
    assert ties == ((35, 93, 95), (35, 93, 0))
    assert check(abs, identity, 4, ((), (((), (-1, 1) * 50),))) == ((0, 1, 2, 3),)

    ordered = tuple(range(128))
    cold = tuple(range(500, 628))
    dense = (1, 0, -8, 4) * 32
    rows = (ordered, ordered[1:] + (-5,), ordered[::-1], dense, cold,
            cold[2:] + (-3, -2), dense[::-1], ordered, ordered, cold)
    payload = ((), tuple(((), row) for row in rows))
    for k in (0, 1, 8, 63, 128):
        check(identity, abs, k, payload)
        check(lambda x: x % 5, lambda v: v % 2, k, payload)
        check(lambda x: x % 500, lambda v: -v // 10, k, payload)
    # Different source keys produce equal and nearly equal raw columns.
    moved = tuple(v + 1000 for v in ordered)
    rows = (ordered, moved, moved[1:] + (1100,), ordered)
    check(lambda x: x % 1000, abs, 3, ((), tuple(((), row) for row in rows)))


def randomized():
    initial = (("a", 2), ("b", -1), ("gate", 1), ("extra", 8), ("other", -5))
    choices = (-1, 0, 4, -9, 1 << 420, -(1 << 370), 1 << 61)
    for seed in (1, 2):
        rng = Random(seed)
        for fields, score in (((), lambda x: x // 4), (initial, choose)):
            for k in (0, 1, 5, 32):
                for _ in range(3):
                    items = ()
                    frames = []
                    for step in range(18):
                        n = rng.choice((0, 1, 31, 32, 71, 96, 150))
                        n = max(k, n)
                        if step % 6 == 0:
                            items = tuple(rng.sample(range(-500, 500), n))
                        elif step % 6 == 1 and items:
                            items = items[1:] + (rng.choice(choices),)
                        elif step % 6 == 2:
                            items = tuple(rng.choice(choices) for _ in range(n))
                        elif step % 6 == 4:
                            items = items[::-1]
                        updates = rng.sample(fields, rng.randrange(len(fields) + 1))
                        changes = tuple((name, rng.choice(choices)) for name, _ in updates)
                        frames.append((changes, items))
                    check(score, lambda v: (v % 13) - 8, k, (fields, tuple(frames)))


if __name__ == "__main__":
    hand()
    transitions()
    randomized()
    print("PASS hand cases, changing distributions and seeded differential checks")
