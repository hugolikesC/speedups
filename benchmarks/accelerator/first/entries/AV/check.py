"""Compare each reply with independent evaluation and explicit tie breaking."""

from itertools import product
from random import Random

from candidate import run


def reference(score, post, k, payload):
    initial, frames = payload
    fields = dict(initial)
    replies = []
    for changes, items in frames:
        for name, value in changes:
            fields[name] = value
        values = []
        for item in items:
            raw = score(item, fields.__getitem__) if initial else score(item)
            values.append(post(raw))
        if k:
            pairs = sorted((-value, i) for i, value in enumerate(values))
            replies.append(tuple(i for _, i in pairs[:k]))
        else:
            replies.append(tuple(values))
    return tuple(replies)


def check(score, post, initial, frames):
    payload = initial, frames
    size = min((len(items) for _, items in frames), default=1)
    choices = {0, size // 2, size}
    if size:
        choices.add(1)
    for k in choices:
        expected = reference(score, post, k, payload)
        result = run(score, post, k, payload)
        assert type(result) is tuple
        assert all(type(row) is tuple and all(type(x) is int for x in row)
                   for row in result)
        assert result == expected, (k, payload, result, expected)
    return len(choices)


def identity(x):
    return x


def band(x):
    return (x // 5) % 7 - 3


def adjusted(x, read):
    if x == 0:
        return -8
    scale = read("left") if read("mode") < 0 else read("right")
    if x % 3 == 0:
        scale += read("extra")
    return scale * x + read("mode")


HUGE = (1 << 301) + 17
INITIAL = (("mode", -1), ("left", 2), ("right", 9), ("extra", -4))
ROW = (5, 0, -2, 5, -1, 2)


def fixed():
    total = 0
    for initial, score in (((), identity), (INITIAL, adjusted)):
        for row in ((), (0,), (-HUGE,), (HUGE,) * 7, ROW, (4, 7, 4),
                    (HUGE, -HUGE, HUGE, 0, 8, 8, 7), tuple(range(257))):
            frame = ((), row)
            total += check(score, identity, initial, (frame,))
            total += check(score, band, initial, (frame,) * 4)
            total += check(score, identity, initial,
                           (frame, ((), row[::-1]), frame, frame))
        total += check(score, band, initial, ())

    assert run(identity, identity, 2, ((), (((), (4, 7, 4)),))) == ((1, 0),)
    changes = (("mode", 1), ("right", -HUGE))
    total += check(adjusted, identity, INITIAL, ((changes, ROW),) * 5)
    # The next mode switch must see the replacement even if its frame reused
    # the old answer. The added position also starts reading the extra field.
    total += check(adjusted, identity, INITIAL, (
        ((), ROW),
        ((("right", 42), ("extra", -HUGE)), ROW),
        ((("mode", 1),), ROW),
        ((("mode", 1),), ROW),
        ((), ROW + (3,)),
        (INITIAL, ROW + (3,)),
        ((), ROW),
    ))
    options = ((), (("left", 2),), (("right", -7),), (("mode", 1),),
               (("mode", -2), ("left", 8)), INITIAL)
    for path in product(options, repeat=3):
        frames = (((), ROW),) + tuple((update, tuple(list(ROW))) for update in path)
        total += check(adjusted, identity, INITIAL, frames)
    return total


def random_cases(seed):
    rng = Random(seed)
    total = 0
    for initial, score in (((), identity), (INITIAL, adjusted)):
        for _ in range(80):
            state = dict(initial)
            frames = []
            lower = rng.choice((0, 1, 4))
            for _ in range(rng.randrange(1, 14)):
                names = rng.sample(tuple(state), rng.randrange(len(state) + 1))
                changes = tuple((name, rng.choice((state[name], rng.randrange(-9, 10))))
                                for name in names)
                state.update(changes)
                if frames and rng.randrange(3):
                    old = frames[-1] if rng.randrange(2) else rng.choice(frames)
                    items = tuple(x for x in old[1])
                else:
                    pool = (0, -1, 1, 3, -HUGE, HUGE, rng.randrange(-30, 30))
                    items = tuple(rng.choice(pool) for _ in range(rng.randrange(lower, 22)))
                frames.append((changes, items))
            total += check(score, rng.choice((identity, band)), initial, tuple(frames))
    return total


if __name__ == "__main__":
    print("Differential cases passed", fixed() + random_cases(1) + random_cases(2))
