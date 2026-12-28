"""Small differential tests with a fresh calculation and a complete position sort."""

from random import Random

import candidate


HUGE = 1 << 190


def identity(x):
    return x


def direct(score, post, k, payload):
    initial, frames = payload
    fields = dict(initial)
    replies = []
    for changes, items in frames:
        for name, replacement in changes:
            fields[name] = replacement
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


def check(score, post, k, payload):
    before = repr(payload)
    expected = direct(score, post, k, payload)
    answer = candidate.run(score, post, k, payload)
    assert type(answer) is tuple
    for reply in answer:
        assert type(reply) is tuple and all(type(v) is int for v in reply)
    assert answer == expected
    assert repr(payload) == before
    return answer


def plain_cases():
    assert check(identity, identity, 0, ((), ())) == ()
    assert check(identity, identity, 0, ((), (((), ()),))) == ((),)
    assert check(identity, identity, 1, ((), (((), (-HUGE,)),))) == ((0,),)
    assert check(identity, identity, 2, ((), (((), (4, 7, 4)),))) == ((1, 0),)
    keys = tuple(range(-128, 128))
    frames = [keys, keys, tuple(reversed(keys)), keys]
    for pos in (0, 31, 32, 63, 127, 225, 255):
        frames.extend((keys[:pos] + (HUGE,) + keys[pos + 1:], keys))
    frames += [keys[:32] + (7, -HUGE) + keys[32:], keys,
               keys[32:], keys, keys[:-32], keys,
               (-HUGE, HUGE, 7, 7) * 64, (-2,) * 256]
    payload = (), tuple(((), items) for items in frames)
    for k in (0, 1, 4, 14, 224):
        check(identity, lambda x: x // 3, k, payload)


def sparse_ties():
    def score(x, read):
        if x == 1:
            return read("a")
        if x == 63:
            return read("b")
        return 10 if x in (0, 32) else -x

    items = tuple(range(128))
    initial = (("a", 10), ("b", 9), ("c", 0), ("d", 4))
    changes = ((), (("c", 1),), (("a", 8), ("b", 10)), (("a", 11),),
               (("c", 2),), (("b", HUGE),), (("a", -HUGE),))
    job = initial, tuple((update, items) for update in changes)
    result = check(score, identity, 2, job)
    # Position 32 never changed. It outranks the tied newcomer at 63.
    assert result[:4] == ((0, 1), (0, 1), (0, 32), (1, 0))
    check(score, identity, 0, job)
    check(lambda x, read: x, identity, 4, job)


FIELDS = (("switch", 0), ("left", -4), ("right", -4), ("extra", HUGE),
          ("base", 10), ("east", -1), ("west", 0), ("unused", -8))


def watched(x, read):
    if x % 5 == 0:
        return x
    value = read("base")
    if x % 4 == 1:
        name = "left" if read("switch") % 2 else "right"
        value += read(name) + read(name)
        if value < 0:
            value += read("extra")
    else:
        value -= read("east" if x < 0 else "west")
    return value - x


def changing_reads():
    items = tuple(range(-96, 96))
    # Switch branches without changing the current answer. New reads still matter.
    edits = ((), (("unused", 1),), (("switch", 1),), (("right", -HUGE),),
             (("left", -8),), (("extra", -HUGE),), (("left", -8),),
             (("base", 33),), (("west", 2),), FIELDS)
    stable = tuple((edit, items) for edit in edits)
    shifted = items[:65] + (HUGE,) + items[65:]
    for k in (0, 1, 5, 192):
        check(watched, identity, k, (FIELDS, stable + (((), shifted),)))
        check(watched, identity, k, (FIELDS, stable[:6] + (((), shifted), ((), items))))
    check(watched, identity, 0, (FIELDS, ()))
    check(watched, identity, 0, (FIELDS, (((("base", 3),), ()), ((), (1,)),
                                        ((("switch", 1),), ()), ((), ()), ((), items))))


def randomized(seed):
    rng = Random(seed)
    for initial, score in (((), lambda x: x * x - x), (FIELDS, watched)):
        names = tuple(name for name, _ in initial)
        for k in (0, 1, 4, 35):
            for _ in range(5):
                frames = []
                items = tuple(range(-60, 68))
                for t in range(14):
                    changes = ()
                    if initial and t:
                        count = rng.choice((0, 1, 1, 2, len(names))) if t > 2 else 1
                        changes = tuple((name, rng.randint(-16, 16))
                                        for name in rng.sample(names, count))
                    if t >= 5:
                        n = rng.choice((k, max(k, 31), max(k, 32), 64, 93, 156))
                        if t % 3 == 0:
                            items = tuple(rng.choices((0, -5, HUGE, -HUGE, 9), k=n))
                        elif t % 3 == 1:
                            items = tuple(rng.randint(-200, 200) for _ in range(n))
                        elif items:
                            i = rng.randrange(len(items))
                            items = items[:i] + (rng.randint(-11, 12),) + items[i + 1:]
                    frames.append((changes, items))
                check(score, lambda x: -(x % 17), k, (initial, tuple(frames)))


if __name__ == "__main__":
    plain_cases()
    sparse_ties()
    changing_reads()
    randomized(1)
    randomized(2)
