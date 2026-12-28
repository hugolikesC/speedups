"""Validate complete ordered previews with fresh reads and a coordinate model."""

import re

import workload


def integer(value):
    return type(value) is int and abs(value) < 2**63


def pairs(entries):
    assert type(entries) is tuple
    unique = set()
    for pair in entries:
        assert type(pair) is tuple and len(pair) == 2
        name, value = pair
        assert type(name) is str and re.fullmatch(r"[a-zA-Z0-9_]{1,32}", name)
        assert name not in unique and integer(value)
        unique.add(name)
    return unique


def levels(state, n):
    assert state["cols"] > 0 and state["rows"] > 0
    assert state["cols"] * state["rows"] == n
    assert 0 <= state["turn"] < 4 and 31 <= state["cut"] <= 127
    result = []
    for i in range(n):
        base, top = state[f"base_{i}"], state[f"top_{i}"]
        assert 0 <= base <= 31 and (top == 0 or 32 <= top <= 127)
        result.append(base if top == 0 or top > state["cut"] else top)
    return result


def fresh(payload):
    assert type(payload) is tuple and len(payload) == 2
    assert len(repr(payload).encode("ascii")) <= 1048576
    initial, frames = payload
    names = pairs(initial)
    assert 1 <= len(names) <= 128
    state = dict(initial)
    n = state["cols"] * state["rows"]
    assert 1 <= n <= 62
    tiles = {f"{kind}_{i}": i for i in range(n) for kind in ("base", "top")}
    assert names == {"cols", "rows", "cut", "turn"}.union(tiles)
    levels(state, n)
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    count = reviewed = changed = 0
    previous = None
    replies = []
    moves = ((1, 0), (0, 1), (-1, 0), (0, -1))
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        fields = pairs(changes)
        assert fields <= names
        old_cut = state["cut"]
        state.update(changes)
        heights = levels(state, n)
        if previous is not None:
            reviewed += n if state["cut"] != old_cut else len({tiles[f] for f in fields if f in tiles})
            changed += sum(old != new for old, new in zip(previous, heights))
        previous = heights
        assert type(items) is tuple and 8 <= len(items) <= 2048
        count += len(items)
        answers = []
        cols, rows = state["cols"], state["rows"]
        for item in items:
            assert integer(item) and 0 <= item < 2 * n
            score = workload.score(item, state.__getitem__)
            value = workload.post(score)
            assert integer(score) and integer(value)

            # Check the coordinate rules separately from flat array indexing.
            tile, side = divmod(item, 2)
            y, x = divmod(tile, cols)
            dx, dy = moves[(state["turn"] + side) % 4]
            x, y = x + dx, y + dy
            neighbor = heights[y * cols + x] if 0 <= x < cols and 0 <= y < rows else 0
            delta = heights[tile] - neighbor if heights[tile] else 0
            assert score == delta and value == -(-max(0, delta) // 4)
            answers.append(value)
        replies.append(tuple(answers))
    assert 1024 <= count <= 24000
    return tuple(replies), (count, reviewed, changed)


def verify(actual, expected):
    assert type(actual) is tuple and len(actual) == len(expected)
    assert len(repr(actual).encode("ascii")) <= 1048576
    for index, (reply, target) in enumerate(zip(actual, expected)):
        assert type(reply) is tuple and all(integer(x) for x in reply)
        if reply != target:
            raise AssertionError((index, reply, target))


def exercise(payload, saved):
    expected, counts = fresh(payload)
    actual = workload.special(payload)
    verify(actual, expected)
    saved.append((actual, expected))
    return expected, counts


def hand_example(saved):
    initial = (("cols", 2), ("rows", 2), ("turn", 0), ("cut", 47),
               ("base_0", 8), ("top_0", 48), ("base_1", 4), ("top_1", 0),
               ("base_2", 12), ("top_2", 64), ("base_3", 0), ("top_3", 0))
    edits = ((), (("cut", 48),), (("base_0", 1),), (("turn", 1),),
             (("top_0", 0), ("cut", 64)), (("turn", 0),),
             (("turn", 2), ("cut", 31)), (("turn", 3), ("base_0", 0)))
    expected = ((1, 0, 1, 1, 3, 3, 0, 0),
                (11, 9, 1, 1, 3, 3, 0, 0),
                (11, 9, 1, 1, 3, 3, 0, 0),
                (9, 12, 1, 0, 3, 3, 0, 0),
                (0, 1, 1, 1, 16, 16, 0, 0),
                (0, 0, 1, 1, 16, 16, 0, 0),
                (1, 1, 1, 1, 3, 3, 0, 0),
                (0, 0, 1, 1, 3, 3, 0, 0))
    items = tuple(range(8)) * 16
    result, _ = exercise((initial, tuple((edit, items) for edit in edits)), saved)
    verify(result, tuple(row * 16 for row in expected))


def reroute(saved):
    # The first turn switches to a different neighbor of identical height.
    # A later edit to that neighbor must still reach the face.
    initial = (("cols", 2), ("rows", 2), ("turn", 0), ("cut", 31),
               ("base_0", 20), ("top_0", 0), ("base_1", 8), ("top_1", 0),
               ("base_2", 8), ("top_2", 0), ("base_3", 0), ("top_3", 0))
    edits = ((), (("turn", 1),), (("base_2", 7),), (("base_1", 24),),
             (("turn", 0),), (("top_1", 64),), (("cut", 64),),
             (("base_1", 0),), (("cut", 63),), (("top_0", 64), ("cut", 64)),
             (("top_1", 0),), (("base_0", 0),), (("cut", 63),))
    expected = (3, 3, 4, 4, 0, 0, 0, 0, 5, 0, 16, 16, 0)
    frames = tuple((edit, (0,) * (2048 if f == 11 else 128))
                   for f, edit in enumerate(edits))
    result, _ = exercise((initial, frames), saved)
    verify(result, tuple((value,) * len(items)
                         for value, (_, items) in zip(expected, frames)))


def reshape(saved):
    # Exercise extremes of the footprint and partial, reordered view requests.
    for n in (1, 62):
        initial = [("cols", 1), ("rows", n), ("turn", 0), ("cut", 127)]
        for i in range(n):
            initial.extend(((f"base_{i}", i % 32), (f"top_{i}", 127 - i)))
        frames = []
        for f in range(12):
            cols = 1 if f < 4 or f >= 8 else n
            edits = (("turn", f % 4), ("cols", cols), ("rows", n // cols),
                     ("cut", 127 if f % 3 else 31),
                     ("base_0", f % 2), ("top_0", 0 if f % 2 else 127))
            items = tuple((17 * j + f) % (2 * n) for j in range(90 + f))
            frames.append((edits, items))
        exercise((tuple(initial), tuple(frames)), saved)


def main():
    label = workload.label()
    assert type(label) is str and re.fullmatch(r"[a-zA-Z0-9 -]{1,60}", label)
    saved = []
    earlier = None
    for seed in (1, 2):
        jobs = workload.cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        for kind, payload in jobs.items():
            if earlier is not None:
                assert payload != earlier[kind]
            expected, (count, reviewed, changed) = exercise(payload, saved)
            initial, frames = payload
            assert len(set(expected)) > 1 and 0 < changed <= reviewed
            print(seed, kind, len(initial), "fields,", len(frames), "frames,", count,
                  "items,", changed, "changed levels among", reviewed, "candidate tiles")
            reversed_job = (initial[::-1], tuple((batch[::-1], items[::-1])
                                                 for batch, items in frames))
            backwards, _ = exercise(reversed_job, saved)
            verify(backwards, tuple(row[::-1] for row in expected))
        assert jobs == workload.cases(seed)
        earlier = jobs
    hand_example(saved)
    reroute(saved)
    reshape(saved)
    for actual, expected in saved:
        verify(actual, expected)
    print("PASS", len(saved), "complete jobs with retained replies")


if __name__ == "__main__":
    main()
