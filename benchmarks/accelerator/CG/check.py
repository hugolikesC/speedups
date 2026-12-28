"""Check complete proposal sheets with fresh calls and an independent room rule."""

import re

import workload


def integer(x):
    return type(x) is int and abs(x) < 2 ** 63


def independent(item):
    size, *rooms = item.to_bytes(5, "little")
    eligible = [(seats, room) for room, seats in enumerate(rooms) if seats >= size]
    if not size or not eligible:
        return -1, 0, False
    seats, room = min(eligible)
    spare = seats - size
    code = room + 1 + 4 * int(spare >= 4) + 4 * int(spare >= 8)
    return 4 * spare + room, code, rooms.count(seats) > 1


def verify_output(actual, expected):
    assert type(actual) is tuple and len(actual) == len(expected)
    for i, (answer, wanted) in enumerate(zip(actual, expected)):
        assert type(answer) is tuple and all(map(integer, answer))
        assert answer == wanted, (i, answer, wanted)


def inspect(payload):
    assert type(payload) is tuple and len(payload) == 2
    initial, frames = payload
    assert type(initial) is tuple and initial == ()
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    before = repr(payload)
    assert len(before.encode("ascii")) <= 2 ** 20

    expected = []
    count = ties = repeated_scores = 0
    layouts = set()
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        assert type(changes) is tuple and changes == ()
        assert type(items) is tuple and 8 <= len(items) <= 2048
        scores = []
        answers = []
        for item in items:
            assert integer(item) and 0 <= item < 2 ** 40
            raw = workload.score(item)
            code = workload.post(raw)
            assert integer(raw) and integer(code)
            want, decision, tied = independent(item)
            assert (raw, code) == (want, decision)
            scores.append(raw)
            answers.append(code)
            ties += tied
            layouts.add(item >> 8)
        count += len(items)
        repeated_scores += len(items) - len(set(scores))
        expected.append(tuple(answers))
    assert 1024 <= count <= 24000
    expected = tuple(expected)
    actual = workload.special(payload)
    verify_output(actual, expected)
    assert len(repr(actual).encode("ascii")) <= 2 ** 20

    # Different arrival orders change which layouts are first encountered.
    reverse = tuple(((), items[::-1]) for _, items in reversed(frames))
    verify_output(workload.special(((), reverse)), tuple(f[::-1] for f in reversed(expected)))
    if len(frames) >= 12:
        verify_output(workload.special(((), frames[:12])), expected[:12])
    verify_output(actual, expected)
    assert before == repr(payload)
    return actual, (len(frames), count, len(layouts), ties, repeated_scores)


def room(code):
    return 0 if code == 0 else 1 + (code - 1) % 4


def changes(frames, answers):
    edits = winners = 0
    for j in range(1, len(frames)):
        prev, curr = frames[j - 1][1], frames[j][1]
        assert len(prev) == len(curr)
        changed = sum(x != y for x, y in zip(prev, curr))
        moved = sum(room(x) != room(y) for x, y in zip(answers[j - 1], answers[j]))
        assert moved <= changed <= 5
        if j == 1:
            assert changed == moved == 1
        edits += changed
        winners += moved
    print("calendar edits", edits, "room changes", winners)


def edges():
    sample = ((16, 16, 16, 32, 64), (17, 16, 16, 32, 64), (12, 16, 16, 32, 64),
              (13, 16, 16, 32, 64), (15, 0, 18, 18, 28), (22, 40, 10, 0, 26),
              (255, 255, 255, 255, 255), (0, 16, 16, 32, 64), (65, 16, 16, 32, 64))
    items = tuple(int.from_bytes(bytes(row), "little") for row in sample)
    want = (1, 11, 5, 1, 2, 8, 1, 0, 0)
    assert tuple(workload.post(workload.score(x)) for x in items) == want
    verify_output(workload.special(((), (((), items),))), (want,))

    layouts = ((0, 0, 0, 0), (255, 255, 255, 255), (1, 2, 3, 4), (255, 8, 4, 1),
               (0, 8, 8, 19), (40, 36, 12, 0), (3, 7, 15, 24), (251, 255, 247, 240))
    frames = []
    for rooms in layouts:
        items = tuple(int.from_bytes(bytes((n, *rooms)), "little") for n in range(256))
        frames.append(((), items))
    inspect(((), tuple(frames)))


def main():
    name = workload.label()
    assert type(name) is str and re.fullmatch("[A-Za-z0-9 -]{1,60}", name)
    first = workload.cases(1)
    print("seed stream frames items layouts tied_winners duplicate_scores")
    for seed in (1, 2):
        cases = workload.cases(seed)
        assert type(cases) is dict and tuple(cases) == ("ordinary", "adverse")
        assert cases == workload.cases(seed)
        for kind, payload in cases.items():
            assert workload.label() == name
            if seed == 2:
                assert first[kind] != payload
            answers, counts = inspect(payload)
            print(seed, kind, *counts)
            if kind == "ordinary":
                changes(payload[1], answers)
    edges()
    print("PASS")


if __name__ == "__main__":
    main()
