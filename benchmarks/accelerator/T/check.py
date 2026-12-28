"""Exact checks for the freight timetable review."""

from bisect import bisect_right
from itertools import product
import re

import workload


def integer(n):
    assert type(n) is int and abs(n) < 2**63


def bounded_repr(data):
    text = repr(data)
    assert text.isascii() and len(text) <= 2**20


def fields(pairs):
    assert type(pairs) is tuple
    for pair in pairs:
        assert type(pair) is tuple and len(pair) == 2
        key, value = pair
        assert type(key) is str and re.fullmatch(r"[a-zA-Z0-9_]{1,32}", key)
        integer(value)
        if key[:3] in ("arr", "dep"):
            assert -1 <= value < 1440
        else:
            assert 0 <= value < 16
    assert len(dict(pairs)) == len(pairs)


def check_value(item, state):
    value = workload.score(item, state.__getitem__)
    grade = workload.post(value)
    integer(value)
    integer(grade)
    i, j = map(str, divmod(item, 32))
    a, d = state["arr" + i], state["dep" + j]
    u, v = state["src" + i], state["dst" + j]
    low, high = sorted((u, v))
    required = (10 if low < 8 <= high else 6) + 2 * (high - low)
    assert value == (-1 if a == -1 or d < a + 6 else d - a - required)
    assert grade == bisect_right((0, 5, 10, 15, 20, 25, 30), value)
    return grade


def verify(payload):
    assert type(payload) is tuple and len(payload) == 2
    bounded_repr(payload)
    initial, frames = payload
    fields(initial)
    assert 1 <= len(initial) <= 128
    state = dict(initial)
    assert set(state) == {tag + str(i) for i in range(32)
                          for tag in ("arr", "src", "dep", "dst")}
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    expected = []
    total = 0
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        fields(changes)
        assert all(key in state for key, _ in changes)
        state.update(changes)
        assert type(items) is tuple and 8 <= len(items) <= 2048
        for item in items:
            integer(item)
            assert 0 <= item < 1024
        total += len(items)
        expected.append(tuple(check_value(i, state) for i in items))
    assert 1024 <= total <= 24000
    result = workload.special(payload)
    assert type(result) is tuple and len(result) == len(frames)
    for row in result:
        assert type(row) is tuple
        for answer in row:
            integer(answer)
    bounded_repr(result)
    assert result == tuple(expected)
    # The same calculation also works with a one-pass frame iterator.
    assert workload.special((initial, iter(frames))) == result
    return result


def reuse_checks(payload, replies):
    """Validate batch reuse using the prior callback reads alone."""
    initial, frames = payload
    state = dict(initial)
    changed = {}
    saved = {}
    safe = unrelated = positions = 0
    for index, (changes, items) in enumerate(frames):
        for key, value in changes:
            if state[key] != value:
                state[key] = value
                changed[key] = index
        if items in saved:
            previous, reads = saved[items]
            if all(changed.get(k, -1) <= previous for k in reads):
                assert replies[previous] == replies[index]
                safe += 1
                positions += len(items)
                if max(changed.values(), default=-1) > previous:
                    unrelated += 1
                saved[items] = index, reads
                continue

        touched = set()

        def read(key):
            touched.add(key)
            return state[key]

        row = tuple(workload.post(workload.score(i, read)) for i in items)
        assert row == replies[index]
        saved[items] = index, touched
    print("  prior read sets validate", safe, "requests covering", positions,
          "positions including", unrelated, "requests after unrelated changes")


def hand_example():
    state = {key + str(i): value for i in range(32)
             for key, value in (("arr", 100), ("dep", 115), ("src", 7), ("dst", 7))}
    state.update(arr1=105, dep1=122, src1=8, dst1=8)
    first = (0, 1, 32, 33, 1, 0, 33, 32) * 16
    second = (33, 32, 1, 0, 33, 0, 32, 1) * 16
    frames = (
        ((), first),
        ((("arr0", 105), ("dep0", 125)), second),
        ((("src0", 8),), first),
        ((("dst31", 11), ("arr0", 105)), second),
        ((("dst0", 8), ("arr1", -1)), first),
        ((("arr1", 105), ("dep1", -1)), second),
        ((("dep0", 175), ("src1", 0), ("dst0", 15)), first),
        ((("dep0", 110), ("dep1", 111), ("dst1", 8)), second),
    )
    # Hand grades in the order 0->0, 0->1, 1->0, 1->1.
    grades = (
        (2, 3, 0, 3), (3, 2, 2, 3), (2, 3, 2, 3), (2, 3, 2, 3),
        (3, 3, 0, 0), (3, 0, 3, 0), (7, 0, 7, 0), (0, 1, 0, 0),
    )
    result = verify((tuple(state.items()), frames))
    order = (0, 1, 32, 33)
    for row, (_, items), levels in zip(result, frames, grades):
        assert row == tuple(levels[order.index(item)] for item in items)


def boundaries():
    # Exercise both ends of the row and column slices. Change both
    # fields on the same endpoint in a single frame and undo a change.
    initial = tuple((key + str(i), val) for i in reversed(range(32))
                    for key, val in (("dep", 105), ("src", 0), ("arr", 100), ("dst", 15)))
    complete = tuple(range(1024))
    other = (1023, 1022, 31, 30) * 2
    frames = (
        ((), complete),
        ((("dst0", 0), ("dep0", 106), ("src31", 15), ("arr31", 99)), other),
        ((), complete),
        ((("dep0", 170),), other),
        ((("arr0", 101),), other),
        ((("dep0", 106),), complete),
        ((("dep31", 169),), tuple(reversed(complete))),
        ((("dep31", 170),), complete),
        ((), complete),
    )
    verify((initial, frames))
    state = dict(initial)
    for src, dst, gap in product(range(16), range(16), (5, 6, 35, 36, 69, 70)):
        state.update(src0=src, dst0=dst, dep0=100 + gap)
        check_value(0, state)
    for arr, dep, keys in (
        (-1, 150, ["arr0"]),
        (100, -1, ["arr0", "dep0"]),
        (100, 105, ["arr0", "dep0"]),
        (100, 106, ["arr0", "dep0", "src0", "dst0"]),
    ):
        state.update(arr0=arr, dep0=dep)
        seen = []

        def read(field):
            seen.append(field)
            return state[field]

        workload.score(0, read)
        assert seen == keys


def main():
    name = workload.label()
    assert type(name) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,60}", name)
    hand_example()
    boundaries()
    previous = None
    for seed in (1, 2):
        data = workload.cases(seed)
        assert type(data) is dict and tuple(data) == ("ordinary", "adverse")
        assert all(type(key) is str for key in data)
        assert data == workload.cases(seed)
        for kind, payload in data.items():
            if previous is not None:
                assert payload[0] != previous[kind][0]
                assert payload[1] != previous[kind][1]
            results = verify(payload)
            requests = [items for changes, items in payload[1]]
            print(seed, kind, len(requests), "frames", sum(map(len, results)),
                  "items", len(set(requests)), "distinct ordered requests")
            reuse_checks(payload, results)
        assert data == workload.cases(seed)
        previous = data
    print("All checks passed")


if __name__ == "__main__":
    main()
