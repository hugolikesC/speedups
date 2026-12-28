"""Differential checks with a per-position, full-sort oracle."""

from random import Random

import kernel


def compare(score, post, initial, k, capacity, frames, prefix_lengths=None):
    state = None if initial is None else initial.copy()
    original = None if initial is None else initial.copy()
    stream = kernel.make(score, post, initial, k, capacity)
    assert stream.fields is None if state is None else stream.fields is not initial
    replies, saved = [], []
    total = 0
    for items, changes in frames:
        frozen = tuple(list(items)), changes.copy()
        if state is None:
            results = tuple(post(score(x)) for x in items)
        else:
            state.update(changes)
            results = tuple(post(score(x, state.__getitem__)) for x in items)
        if k is not None:
            assert len(items) >= k
            order = sorted(range(len(items)), key=lambda i: (-results[i], i))
            expected = tuple(order[:k])
        else:
            expected = results

        answer = stream.apply(items, changes)
        assert type(answer) is tuple and all(type(x) is int for x in answer)
        assert answer == expected, (k, capacity, len(saved), answer, expected)
        assert initial == original and (items, changes) == frozen
        assert stream.fields == state
        replies.append(answer)
        saved.append((items, changes, frozen, expected))
        total += len(items)

        # Verify the entire reserve as well as the visible winners.
        if stream.head is not None:
            assert k is not None and k <= len(stream.head) <= k + 8
            assert stream.head == order[:len(stream.head)]
            assert stream.cutoff == results[stream.head[-1]]
            assert stream.members == {x: items.count(x) for x in set(items)}
            if prefix_lengths is not None:
                prefix_lengths.append(len(stream.head))
        assert len(stream.values) <= capacity and len(stream.posts) <= capacity
        assert tuple(stream.raw_order) == tuple(stream.posts)
        if stream.previous is not None:
            assert 0 < capacity and len(stream.previous) <= capacity
            assert stream.previous == items and stream.answer == answer
            assert set(items) == set(stream.members) <= stream.values.keys()
        else:
            assert stream.members is stream.answer is stream.head is stream.cutoff is None
        if state is not None:
            assert stream.deps.keys() == stream.values.keys()
            for x, names in stream.deps.items():
                assert all(x in stream.users[name] for name in names)
            for name, keys in stream.users.items():
                assert name in state and all(name in stream.deps[x] for x in keys)
        else:
            assert not stream.deps and not stream.users
        if not capacity:
            assert stream.previous is None and not stream.users

    for answer, (items, changes, frozen, expected) in zip(replies, saved):
        assert answer == expected and (items, changes) == frozen
    return total, replies


def hand_checks():
    def score(x, read):
        if x < 0:
            return -x
        if x == 0:
            return read("right") if read("switch") else read("left")
        if x == 1:
            return read("left") + read("left") - read("right")
        return x

    initial = {"switch": 0, "left": 12, "right": 18}
    items = (0, 1, 0, -10, 2)
    frames = [(items, {}), (items, {"switch": 1, "left": 15, "right": 9})]
    total, mapped = compare(score, lambda v: v // 3, initial, None, 5, frames)
    n, ranked = compare(score, lambda v: v // 3, initial, 3, 5, frames)
    assert mapped == [(4, 2, 4, 3, 0), (3, 7, 3, 3, 0)]
    assert ranked == [(0, 2, 3), (1, 0, 2)]
    total += n

    # A branch switches to another dependency with the same visible value.
    frames = [((0,), {}), ((0,), {"switch": 1, "right": 13}),
              ((0,), {"left": 50}), ((0,), {"right": -45})]
    n, answers = compare(score, lambda v: v // 3, initial, None, 1, frames)
    assert answers == [(4,), (4,), (4,), (-15,)]
    total += n
    frames = [((), {}), ((-2, -2, -3), {}), ((), {})]
    n, _ = compare(score, abs, {}, None, 2, frames)
    return total + n


def field_score(x, read):
    return read(str(x))


def reserve_checks():
    # Exhaust a prefix of equal scores, then edit both sides of its boundary.
    items = tuple(range(96))
    fields = {str(i): 5 for i in range(100)}
    fields["99"] = -1
    frames = [(items, {})]
    frames.extend((items, {str(i): -1}) for i in range(9))
    frames.append((items, {"0": 5}))
    items = (99,) * 3 + items
    frames.extend([(items, {}), (items, {"99": 5}), (items, {"99": 9})])
    items = items[:12] + (96, 97) + items[19:]
    frames.append((items, {"99": 5, "1": 6}))
    items = items[:2] + (98,) + items[2:]
    frames.append((items, {"98": 5}))
    items = items[-1:] + items[1:-1] + items[:1]
    frames.append((items, {"2": 5, "4": 8}))
    items = items[::-1]
    frames.append((items, {"99": 6}))
    items = (99,) * 36 + items[36:]
    frames.extend([(items, {}), (items, {"99": -3}), (items, {"99": 17})])
    frames.append((items, {str(i): 12 - i % 5 for i in range(100)}))
    sizes = []
    n, answers = compare(field_score, int, fields, 4, 128, frames, sizes)
    assert sizes[:10] == [12, 11, 10, 9, 8, 7, 6, 5, 4, 12]
    assert answers[9] == (9, 10, 11, 12)
    assert answers[10] == (0, 9, 10, 11)
    assert answers[12] == (0, 1, 2, 3)
    return n


def boundary_checks():
    # Leave exactly three tracked ties with the next hidden tie at position
    # 11. Then splice before, across or after it as a tracked leader falls.
    items = tuple(range(64))
    fields = {str(i): 5 for i in range(66)}
    fields["65"] = 6
    drops = {str(i): -1 for i in range(8)}
    total = 0
    for start in (0, 7, 8, 9, 10, 11, 12, 61):
        for removed, added in ((0, (64, 64)), (3, ()), (3, (65,))):
            edited = items[:start] + added + items[start + removed:]
            for changes in ({"8": -2}, {"8": -2, "2": 5}):
                frames = [(items, {}), (items, drops), (edited, changes)]
                sizes = []
                n, answers = compare(field_score, int, fields, 3, 66, frames, sizes)
                assert answers[1] == (8, 9, 10)
                if start == 0 and not removed and "2" not in changes:
                    assert sizes == [11, 3, 4]
                if start == 9 and not added:
                    assert sizes == [11, 3, 11]
                total += n
    return total


def sparse_frames(rng):
    items = tuple(rng.randrange(80) for _ in range(128))
    yield items, {}
    for step in range(100):
        edit = step % 10
        if edit == 2:
            i, j = rng.sample(range(len(items)), 2)
            updated = list(items)
            updated[i], updated[j] = updated[j], updated[i]
            items = tuple(updated)
        elif edit == 4:
            i = rng.randrange(len(items) + 1)
            items = items[:i] + tuple(rng.randrange(80) for _ in range(3)) + items[i:]
        elif edit == 7:
            i = rng.randrange(len(items) - 2)
            items = items[:i] + items[i+3:]
        elif edit == 8:
            i = rng.randrange(len(items))
            items = items[:i] + (rng.randrange(80),) + items[i+1:]
        count = 0 if edit == 6 else rng.randrange(1, 5)
        yield items, {str(rng.randrange(80)): rng.randrange(-6, 7) for _ in range(count)}


HUGE = (1 << 263) + 7


def plain(x):
    return x * x - x * 19


def watched(x, read):
    if x < 0:
        return plain(x)
    i = (x + read("mode")) % 11
    value = read(str(i))
    if value % 2:
        return x + read("offset") - read(str((i + value) % 11))
    return x - value - read(str(i))


def convert(raw):
    q = raw // 7
    return -q if q % 3 else q


def varied_frames(rng, initial, k):
    minimum = k or 0
    keys = tuple(range(-6, 68)) + (HUGE, -HUGE)
    state = None if initial is None else initial.copy()
    for step in range(15):
        if step in (0, 10):
            items = tuple(rng.choices(keys, k=minimum))
        elif step in (1, 6, 11):
            items = tuple(rng.choices(keys, k=rng.choice((63, 97, 116))))
        elif step in (4, 9):
            items = items[::-1]
        elif step in (5, 13):
            items = tuple(rng.sample(keys, 64))
        elif step == 7:
            items = (HUGE, -HUGE) * 47
        elif step == 12:
            items = tuple(list(items))
        changes = {}
        if state is not None:
            if step in (2, 7, 13):
                changes = {field: rng.randrange(-80, 81) for field in state}
            elif step in (3, 8, 14):
                changes = {"mode": state["mode"], "offset": state["offset"]}
            elif step in (4, 6, 12):
                changes = {"offset": rng.choice((-HUGE, HUGE)), "2": step}
            elif step in (5, 10):
                changes = {"mode": step}
            state.update(changes)
        yield items, changes


def main():
    total = hand_checks() + reserve_checks() + boundary_checks()
    rng = Random(1)
    fields = {str(i): rng.randrange(-6, 7) for i in range(80)}
    total += compare(field_score, lambda x: x // 2, fields, 7, 150, sparse_frames(rng))[0]
    # Unique keys fill the cache. Single replacements must retire old links.
    items = tuple(range(91))
    frames = [(items, {})]
    fields = {str(i): i % 8 for i in range(200)}
    for x in range(91, 151):
        i = rng.randrange(len(items))
        items = items[:i] + (x,) + items[i+1:]
        frames.append((items, {str(x): x, str(items[i-1]): -x}))
    total += compare(field_score, int, fields, 3, 91, frames)[0]
    rng = Random(2)
    initial = {"mode": -1, "offset": HUGE, **{str(i): i for i in range(11)}}
    for score, fields in ((plain, None), (watched, initial)):
        for k in (None, 1, 7, 31):
            for capacity in (0, 1, 19, 96, 180):
                frames = varied_frames(rng, fields, k)
                total += compare(score, convert, fields, k, capacity, frames)[0]
    assert total < 80_000
    print(f"Passed exact replies, prefix and storage checks for {total} positions.")


if __name__ == "__main__":
    main()
