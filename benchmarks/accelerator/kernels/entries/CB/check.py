"""Small deterministic differential checks, including cache invariants."""

from random import Random

import kernel


def reference(items, fields, score, post, k):
    def read(field_name):
        return fields[field_name]

    if fields is None:
        values = tuple(post(score(x)) for x in items)
    else:
        values = tuple(post(score(x, read)) for x in items)
    if k is None:
        return values
    return tuple(sorted(range(len(items)), key=lambda i: (-values[i], i))[:k])


def check_state(stream, capacity, fields, score, post):
    source, transform = stream._source, stream._transform
    assert stream._fields == fields
    for bank in (source, transform):
        assert len(bank.values) <= capacity
        assert set(bank.trial).isdisjoint(bank.protected)
        assert set(bank.trial) | set(bank.protected) == set(bank.values)
        assert bank.edges.keys() <= bank.values.keys()
    assert not transform.edges
    assert all(post(v) == result for v, result in transform.values.items())
    if stream._view is not None:
        order, members, answer, _ = stream._view
        assert 0 < len(order) <= capacity
        assert set(order) == members and members <= source.values.keys()
        assert len(answer) <= len(order)

    # Replay all resident keys independently, including off-frame keys.
    expected = {}
    for key, result in source.values.items():
        seen = set()

        def observe(field_name):
            seen.add(field_name)
            return fields[field_name]

        raw = score(key) if fields is None else score(key, observe)
        assert post(raw) == result
        groups = source.edges.get(key, ())
        assert len(groups) == len(seen)
        for name in seen:
            expected.setdefault(name, set()).add(key)
            assert any(group is stream._users[name] for group in groups)
    if fields is not None and capacity:
        assert not stream._seen and stream._users.keys() <= fields.keys()
        assert {n: s for n, s in stream._users.items() if s} == expected


def exercise(score, post, initial, k, capacity, frames, inspect_frame=None):
    fields = None if initial is None else initial.copy()
    given = None if initial is None else initial.copy()
    stream = kernel.make(score, post, given, k, capacity)
    assert given == initial
    if given:
        given[next(iter(given))] += 1  # The stream must own its field copy.
    original = None if given is None else given.copy()
    saved = []
    for step, (items, changes) in enumerate(frames):
        inputs = tuple(list(items)), changes.copy()
        if fields is not None:
            fields.update(changes)
        expected = reference(items, fields, score, post, k)
        answer = stream.apply(items, changes)
        assert type(answer) is tuple and all(type(v) is int for v in answer)
        assert answer == expected, (step, k, capacity, answer, expected)
        assert inputs == (items, changes) and given == original
        saved.append((answer, expected, inputs, items, changes))
        check_state(stream, capacity, fields, score, post)
        if inspect_frame is not None:
            inspect_frame(step, stream)
    for answer, expected, inputs, items, changes in saved:
        assert answer == expected and inputs == (items, changes)
    return [row[0] for row in saved]


def branch_case():
    def switched(key, read):
        if key != 1:
            return 9 if key == 0 else 10
        name = "b" if read(field_name="gate") else "a"
        return 2 * read(name) - read(name)

    def bucket(value):
        return value // 10

    initial = {"gate": 0, "a": 10, "b": 11}
    items = (1, 0, 1, 2)
    frames = [(items, {}), (items, {"gate": 1}), (items, {"a": 90}),
              (items, {"b": -11}), (items, {"b": -11}),
              (items, {"gate": 0, "b": 123, "a": 10}),
              ((2, 1, 1, 0), {})]
    for capacity in (0, 1, 4, 8):
        full = exercise(switched, bucket, initial, None, capacity, frames)
        top = exercise(switched, bucket, initial, 2, capacity, frames)
        assert full == ([(1, 0, 1, 1)] * 3 + [(-2, 0, -2, 1)] * 2
                        + [(1, 0, 1, 1), (1, 1, 1, 0)])
        assert top == [(0, 2)] * 3 + [(3, 1)] * 2 + [(0, 2), (0, 1)]
        exercise(switched, bucket, initial, 4, capacity, frames)
        exercise(switched, bucket, initial, None, capacity,
                 [(items, {}), ((), {"a": -51}), ((1,), {}), ((), {})])
        exercise(lambda x, read: x, bucket, {}, None, capacity,
                 [((), {}), ((-3, -3, 1), {}), ((0,), {})])


def sweep_case():
    def score(key, read):
        return 3 * (key + read("base"))

    hot = (0, 1, 2)
    frames = [(hot, {}), (hot, {})]
    for i in range(5):
        start = 100 + 40 * i
        frames.append((tuple(range(start, start + 40)), {"unused": i}))
    frames.append((hot, {}))

    def inspect_frame(step, stream):
        bank = stream._source
        if step:
            assert set(bank.protected) == set(hot)
        if 2 <= step < 7:
            assert set(bank.trial) == {frames[step][0][0]}
            assert set(bank.edges) == set(hot) | set(bank.trial)

    for k in (None, 1, 3):
        exercise(score, abs, {"base": -7, "unused": 0}, k, 4, frames, inspect_frame)


def plain(x):
    return x // 3 if x % 3 else 0


def watched(x, read):
    if x % 7 == 0:
        return plain(x)
    gate = read("gate")
    name = ("a", "b", "c")[(gate + x) % 3]
    bias = read(name)
    if (bias + gate) & 1:
        bias -= read("extra")
    return plain(x) + bias + read(name)


def post(value):
    return value // 13 - 3 if value % 4 else 0


def random_frames(rng, initial, k):
    wide = 1 << 187
    pool = (-wide, wide, wide + 1, -2, -1, 0, 1, 2, 4, 11, 18)
    fields = {} if initial is None else initial.copy()
    items = ()
    for step in range(24):
        edit = step % 6
        if edit not in (1, 2, 3):
            size = max(k or 0, 0 if step == 12 else rng.randrange(1, 35))
            items = tuple(rng.choice(pool) if rng.randrange(4)
                          else rng.randint(-100, 100) for _ in range(size))
        elif edit == 3:
            items = items[::-1]
        changes = {}
        if fields:
            name = rng.choice(tuple(fields))
            if edit == 1:
                changes[name] = fields[name]
            elif edit == 2:
                changes["gate"] = fields["gate"] + 1
            elif edit == 3:
                changes[name] = rng.choice(pool)
            elif edit == 4:
                changes = {n: rng.choice(pool) for n in fields}
            elif edit == 0:
                changes[name] = fields[name] - wide
            fields.update(changes)
        yield items, changes


def main():
    branch_case()
    sweep_case()
    initial = {"gate": 0, "a": 11, "b": -2, "c": 8, "extra": -(1 << 132)}
    for seed in (1, 2):
        rng = Random(seed)
        for score, fields in ((plain, None), (watched, initial)):
            for k in (None, 1, 3, 9):
                frames = list(random_frames(rng, fields, k))
                for capacity in (0, 1, 4, 12, 40):
                    exercise(score, post, fields, k, capacity, frames)


if __name__ == "__main__":
    main()
