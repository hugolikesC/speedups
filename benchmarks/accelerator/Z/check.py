"""Check complete source browser frames against fresh public callbacks."""

import workload


def integer(value):
    assert type(value) is int and abs(value) < 2**63


def bounded(value):
    text = repr(value)
    assert text.isascii() and len(text) <= 1048576


def pairs(entries):
    assert type(entries) is tuple
    result = {}
    for pair in entries:
        assert type(pair) is tuple and len(pair) == 2
        key, value = pair
        assert type(key) is str and key.isascii() and 1 <= len(key) <= 32
        assert all(c.isalnum() or c == "_" for c in key)
        assert key not in result
        integer(value)
        result[key] = value
    return result


def metadata(state, n):
    assert state["parser"] >= 0 and state["radius"] >= 0
    for i in range(n):
        assert state[f"rev_{i}"] >= 0 and state[f"indexed_{i}"] >= -1
        assert state[f"schema_{i}"] >= 0
        assert 0 <= state[f"lo_{i}"] <= state[f"hi_{i}"] <= state[f"size_{i}"]


def fresh(payload):
    assert type(payload) is tuple and len(payload) == 2
    bounded(payload)
    initial, frames = payload
    state = pairs(initial)
    assert 1 <= len(state) <= 128
    n, remainder = divmod(len(state) - 2, 6)
    assert not remainder and 1 <= n <= 21
    metadata(state, n)
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    results = []
    total = 0
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        updates = pairs(changes)
        assert all(key in state for key in updates)
        state.update(updates)
        metadata(state, n)
        assert type(items) is tuple and 8 <= len(items) <= 2048
        total += len(items)
        answers = []
        for item in items:
            integer(item)
            assert 0 <= item < n
            raw = workload.score(item, state.__getitem__)
            integer(raw)
            badge = workload.post(raw)
            integer(badge)
            assert 0 <= badge <= 4
            answers.append(badge)
        results.append(tuple(answers))
    assert 1024 <= total <= 24000
    return tuple(results)


def check(payload):
    expected = fresh(payload)
    actual = workload.special(payload)
    bounded(actual)
    assert type(actual) is tuple and len(actual) == len(expected)
    for j, (answer, wanted) in enumerate(zip(actual, expected)):
        assert type(answer) is tuple and len(answer) == len(wanted)
        for i, value in enumerate(answer):
            integer(value)
            if value != wanted[i]:
                raise AssertionError((j, i, value, wanted[i]))
    return actual


def hand_example():
    initial = (("parser", 7), ("radius", 10),
               ("rev_0", 4), ("indexed_0", 4), ("schema_0", 7),
               ("size_0", 6000), ("lo_0", 2), ("hi_0", 6),
               ("rev_1", 10), ("indexed_1", 9), ("schema_1", 7),
               ("size_1", 300000), ("lo_1", 5), ("hi_1", 4086))
    # File 1 starts with a clipped 4096-byte span. One extra byte changes
    # the badge. The next four bytes make no visible difference.
    ab = (0, 1) * 64
    ba = (1, 0) * 64
    frames = (((), ba),
              ((("radius", 11),), ba),
              ((("hi_1", 4090),), ba),
              ((("indexed_1", 10), ("rev_0", 6)), (0,) * 128),
              ((("schema_0", 7),), ba),
              ((("parser", 8), ("schema_0", 8), ("rev_0", 5)), ab),
              ((("schema_1", 8), ("indexed_1", -1)), ab),
              ((("indexed_1", 10), ("rev_1", 11), ("radius", 1),
                ("lo_1", 230000), ("hi_1", 300000)), ba),
              ((("indexed_0", 5), ("indexed_1", 11)), ba))
    expected = ((1, 0), (2, 0), (2, 0), (2, 2), (0, 2),
                (1, 4), (1, 4), (3, 1), (0, 0))
    assert check((initial, frames)) == tuple(pair * 64 for pair in expected)


def limits():
    # Zero-byte files, a restored revision, a full field budget and
    # all the size boundaries. The last update restores the original data.
    sizes = (0, 4096, 4097, 65536, 65537, 262144, 262145)
    badges = (1, 1, 2, 2, 3, 3, 4)
    for n, width in ((1, 128), (21, 2048)):
        fields = [("radius", 0), ("parser", 2)]
        for i in range(n):
            size = sizes[i % len(sizes)]
            fields.extend(((f"schema_{i}", 2), (f"indexed_{i}", 3),
                           (f"rev_{i}", 2), (f"size_{i}", size),
                           (f"lo_{i}", 0), (f"hi_{i}", size)))
        items = tuple(i % n for i in range(width))
        frames = tuple(((("indexed_0", 2 if j % 2 == 0 else 3),), items)
                       for j in range(8))
        answers = check((tuple(fields), frames))
        assert answers[-1] == tuple(badges[i % len(badges)] for i in items)


def span_edges():
    # The radius may extend beyond both ends. Clipping must also work
    # when adding the radius transiently exceeds the field bound.
    largest = 2**63 - 1
    state = dict(parser=0, radius=largest, schema_0=0, size_0=largest,
                 rev_0=1, indexed_0=0, lo_0=largest, hi_0=largest)
    initial = tuple(state.items())
    items = (0,) * 128
    frames = []
    for change, count in (({}, largest), ({"radius": 0}, 0),
                          ({"radius": 12}, 12), ({"indexed_0": 1}, -1),
                          ({"parser": 1}, largest), ({"schema_0": 1}, -1),
                          ({"indexed_0": -1}, largest), ({"rev_0": 0}, largest)):
        state.update(change)
        assert workload.score(0, state.__getitem__) == count
        frames.append((tuple(change.items()), items))
    check((initial, tuple(frames)))


def main():
    label = workload.label()
    assert type(label) is str and label.isascii() and 1 <= len(label) <= 60
    assert all(c.isalnum() or c in " -" for c in label)
    hand_example()
    limits()
    span_edges()
    previous = {}
    for seed in (1, 2):
        jobs = workload.cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == workload.cases(seed)
        for name, payload in jobs.items():
            assert previous.get(name) != payload
            previous[name] = payload
            saved = check(payload)
            initial, frames = payload
            backwards = (initial[::-1], tuple((changes[::-1], items[::-1])
                                               for changes, items in frames))
            assert check(backwards) == tuple(row[::-1] for row in saved)
            assert check((initial, frames[:16])) == saved[:16]
            assert saved == fresh(payload)
            total = sum(len(items) for _, items in frames)
            distinct = sum(len(set(items)) for _, items in frames)
            same = sum(a == b for a, b in zip(saved, saved[1:]))
            print(seed, name, len(frames), "frames,", total, "rows,", distinct,
                  "distinct files summed over frames,", same, "unchanged replies")
        assert jobs == workload.cases(seed)
    print("All input bounds, callback values and complete ordered replies passed.")


if __name__ == "__main__":
    main()
