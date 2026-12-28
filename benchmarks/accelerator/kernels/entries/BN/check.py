"""Deterministic differential checks and invariants for this implementation."""

from random import Random

import kernel


BIG = 1 << 151


def direct(score, post, fields, items, k):
    if fields is None:
        values = tuple(post(score(x)) for x in items)
    else:
        values = tuple(post(score(x, fields.__getitem__)) for x in items)
    if k is None:
        return values
    positions = sorted(range(len(items)), key=lambda i: (-values[i], i))
    return tuple(positions[:k])


def inspect_state(stream, fields, score, post, k, cap):
    # Check all residents, even the ones omitted from this request.
    memo = stream._memo
    assert memo.fields == fields
    assert len(memo) <= cap and len(memo.posts) <= cap
    assert len(memo.posts) == memo.prior_posts
    assert not memo.touched and memo.current is None
    assert not stream._cold or stream._cold.issubset(memo)
    assert not memo.post_cold or memo.post_cold.issubset(memo.posts)
    for raw, value in memo.posts.items():
        assert post(raw) == value

    expected = {}
    for x, value in memo.items():
        def traced(name):
            expected.setdefault(name, set()).add(x)
            return fields[name]

        raw = score(x) if fields is None else score(x, traced)
        assert post(raw) == value
    readers = {name: keys for name, keys in (memo.users or {}).items() if keys}
    assert readers == expected

    order = stream._order
    if order is None:
        assert stream._answer is stream._values is stream._members is None
        assert stream._floor is None
    else:
        assert cap and len(order) <= cap and set(order).issubset(memo)
        if stream._members is not None:
            assert stream._members == set(order)
        assert stream._answer == direct(score, post, fields, order, k)
        if stream._values is not None:
            assert stream._values == tuple(memo[x] for x in order)
        if k is not None:
            assert stream._floor == memo[order[stream._answer[-1]]]


def exercise(score, post, initial, k, cap, frames):
    fields = None if initial is None else initial.copy()
    supplied = None if initial is None else initial.copy()
    stream = kernel.make(score, post, supplied, k, cap)
    assert supplied == fields
    if supplied is not None:
        supplied.clear()
        supplied["external"] = 97
    history = []
    count = 0
    for items, changes in frames:
        prior_items = list(items)
        prior_changes = changes.copy()
        if fields is not None:
            fields.update(changes)
        expected = direct(score, post, fields, items, k)
        answer = stream.apply(items, changes)
        assert type(answer) is tuple and all(type(x) is int for x in answer)
        assert answer == expected, (k, cap, items, changes, expected, answer)
        assert changes == prior_changes and list(items) == prior_items
        inspect_state(stream, fields, score, post, k, cap)
        history.append((answer, expected, items, prior_items, changes, prior_changes))
        count += len(items)
    for answer, expected, items, old_items, changes, old_changes in history:
        assert answer == expected and list(items) == old_items and changes == old_changes
    if supplied is not None:
        assert supplied == {"external": 97}
    return count


def hand_checks():
    def score(key, read):
        if key == 0:
            side = "right" if read("switch") else "left"
            return read(side) + read("switch") - read("switch")
        if key == 1:
            return 10
        return read("low")

    def post(raw):
        return raw // 4

    fields = dict(switch=0, left=9, right=11, low=-9)
    items = (2, 0, 1, 0)
    # Moving to a new dependency leaves the rounded score unchanged.
    # The earlier position at the old threshold must subsequently win a tie.
    steps = [
        ({}, (-3, 2, 2, 2), (1, 2)),
        ({"switch": 1}, (-3, 2, 2, 2), (1, 2)),
        ({"left": BIG, "low": 0}, (0, 2, 2, 2), (1, 2)),
        ({"low": 10}, (2, 2, 2, 2), (0, 1)),
        ({"right": 16}, (2, 4, 2, 4), (1, 3)),
        ({"right": 16, "low": 16}, (4, 4, 2, 4), (0, 1)),
    ]
    count = 0
    for k in (None, 2):
        stream = kernel.make(score, post, fields, k, 4)
        state = fields.copy()
        for edit, mapped, ranked in steps:
            state.update(edit)
            assert stream.apply(items, edit) == (mapped if k is None else ranked)
            inspect_state(stream, state, score, post, k, 4)
            count += len(items)

    def by_name(key, read):
        return read("abcde"[key])

    # Duplicate winners can form a new tie above an old cutoff tie.
    state = dict(a=7, b=9, c=0, d=-8, e=-12)
    items = (0, 1, 0, 2, 3, 2, 4)
    stream = kernel.make(by_name, int, state, 4, 7)
    for changes, answer in [
        ({}, (1, 0, 2, 3)),
        (dict(a=9, d=-1), (0, 1, 2, 3)),
        (dict(b=11, a=1), (1, 0, 2, 3)),
        (dict(a=11, d=2), (0, 1, 2, 4)),
        (dict(d=-11), (0, 1, 2, 3)),
        (dict(a=0, b=1), (1, 0, 2, 3)),
        (dict(b=-1), (0, 2, 3, 5)),
    ]:
        state.update(changes)
        assert stream.apply(items, changes) == answer
        inspect_state(stream, state, by_name, int, 4, 7)
        count += len(items)
    return count


def plain(key):
    return key * 3 - 2


def empty(key, read):
    return -key


def watched(key, read):
    if key % 7 == 0:
        return key
    branch = (read("mode") + key) % 3
    name = ("a", "b", "c")[branch]
    value = read(name)
    if value < 0:
        return key + value + read("bias")
    return key // 2 + read(name) - read("mode")


def bucket(raw):
    return raw // 5


def boundary_checks():
    count = 0
    cap = 9

    def folded(key):
        return key % 1000

    for width in (cap - 1, cap, cap + 1):
        a = tuple(range(width))
        b = tuple(range(50, 50 + width))
        stream = kernel.make(plain, int, None, 3, cap)
        for row in (a, b, a, b, a):
            assert stream.apply(row, {}) == direct(plain, int, None, row, 3)
            assert set(a[:cap]).issubset(stream._memo)
            count += len(row)
        for row in (b, b):
            assert stream.apply(row, {}) == direct(plain, int, None, row, 3)
            count += len(row)
        assert set(b[:cap]).issubset(stream._memo)
        # A source hit bypasses the post table entirely. To exercise the
        # same pattern at that stage, feed fresh source keys on every call.
        stream = kernel.make(folded, int, None, 3, cap)
        for turn, row in enumerate((a, b, a, b, a, b, b)):
            new = tuple(1000 * turn + x for x in row)
            assert stream.apply(new, {}) == direct(folded, int, None, new, 3)
            hot = b if turn == 6 else a
            assert set(hot[:cap]).issubset(stream._memo.posts)
            count += len(row)
        frames = [(row, {}) for row in (a, b, a[::-1], b, b, a * 9, a * 9)]
        for k in (None, 1, width):
            count += exercise(plain, bucket, None, k, cap, frames)

    block = (-1, BIG, 0, -2, 2, 3, BIG)
    repeated = block * 22
    frames = [(repeated[:n], {}) for n in (63, 64, 65, 70, 77, 91)]
    frames.extend([
        (repeated[:32] + (5,) + repeated[33:77], {}),
        ((4, 4, 9, 3) * 20, {}),
        ((-BIG,) * 85, {}),
        (tuple(range(105)), {}),
    ])
    for k in (None, 1, 5, 63):
        for limit in (0, 6, 8, 91):
            count += exercise(plain, bucket, None, k, limit, frames)

    initial = dict(a=3, b=-5, c=0, mode=0, bias=BIG)
    frames = [(repeated[:73], edit) for edit in
              ({}, {"mode": 3}, {"mode": 1, "a": -19}, {"bias": -BIG})]
    for k in (None, 2, 73):
        count += exercise(watched, bucket, initial, k, 74, frames)
    return count


def randomized():
    rng = Random(73619)
    count = 0
    start = dict(a=-5, b=0, c=1, bias=-BIG, mode=BIG)
    keys = tuple(range(-9, 12)) + (BIG, -BIG, -1, -2, 2, 2, 2)
    for score, initial in ((plain, None), (empty, {}), (watched, start)):
        for k in (None, 1, 5):
            for cap in (0, 1, 7, 21, BIG):
                state = initial and initial.copy()
                frames = []
                for i in range(30):
                    if i % 10 == 0 and k is None:
                        items = ()
                    elif i % 5 == 1 and frames:
                        items = frames[-1][0]
                    elif i % 5 == 2:
                        items = frames[-1][0][::-1]
                    elif i % 5 == 4:
                        items = (rng.choice(keys),) * (k or 1)
                    else:
                        size = rng.randint(k or 0, 27)
                        items = tuple(rng.choices(keys, k=size))
                    changes = {}
                    if state:
                        if i % 6 == 0:
                            changes = state.copy()
                        elif i % 6 == 3:
                            changes = {f: rng.randint(-8, 8) for f in state}
                        elif i % 6 != 4:
                            name = rng.choice(tuple(state))
                            changes[name] = rng.choice((BIG, -BIG, -1, 0, 3, 8))
                        state.update(changes)
                    frames.append((items, changes))
                count += exercise(score, bucket, initial, k, cap, frames)
    return count


if __name__ == "__main__":
    total = hand_checks() + boundary_checks() + randomized()
    assert total < 80000
