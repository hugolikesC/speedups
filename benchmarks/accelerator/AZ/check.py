"""Deterministic correctness checks for conveyor previews."""

import re

import workload as app


def integer(value):
    assert type(value) is int and abs(value) < 2**63


def pair(value):
    assert type(value) is tuple and len(value) == 2
    first, second = value
    assert type(first) is tuple and type(second) is tuple
    return first, second


def oracle(word):
    """Resolve ties by lexicographic order on (room, lane)."""
    integer(word)
    assert word >= 0
    height, *rooms = word.to_bytes(8, "little")
    assert 1 <= height <= 127 and max(rooms) <= 127
    fits = [(room, i) for i, room in enumerate(rooms, 1) if room >= height]
    if not fits:
        return -1, 0, False
    room, lane = min(fits)
    slack = room - height
    return 8 * slack + lane, lane + (8 if slack < 8 else 0), rooms.count(room) > 1


def verify(payload):
    original = repr(payload).encode("ascii")
    assert len(original) <= 2**20
    initial, frames = pair(payload)
    assert not initial and 8 <= len(frames) <= 48
    direct = []
    words = set()
    ties = count = 0
    for frame in frames:
        changes, items = pair(frame)
        assert not changes and 8 <= len(items) <= 2048
        count += len(items)
        words.update(items)
        row = []
        for word in items:
            expected_score, expected_command, tied = oracle(word)
            ties += tied
            value = app.score(word)
            integer(value)
            assert value == expected_score
            command = app.post(value)
            integer(command)
            assert command == expected_command
            row.append(command)
        direct.append(tuple(row))
    assert 1024 <= count <= 24000
    expected = tuple(direct)
    actual = app.special(payload)
    assert type(actual) is tuple and actual == expected
    assert len(repr(actual).encode("ascii")) <= 2**20
    for row in actual:
        assert type(row) is tuple
        for command in row:
            integer(command)
    assert app.special(payload) == expected
    if sum(len(items) for _, items in frames[:8]) >= 1024:
        assert app.special(((), frames[:8])) == expected[:8]
    assert repr(payload).encode("ascii") == original
    assert actual == expected
    return count, len(words), ties


def hand_example():
    # Each vector starts with height and contains seven clearances.
    vectors = (
        ((8, 8, 8, 20, 0, 127, 7, 16), 1, 9),
        ((12, 3, 13, 13, 24, 14, 7, 31), 10, 10),
        ((16, 40, 24, 24, 15, 0, 7, 50), 66, 2),
        ((16, 40, 23, 24, 15, 0, 7, 50), 58, 10),
        ((16, 40, 15, 24, 15, 0, 7, 50), 67, 3),
        ((12, 6, 11, 5, 3, 9, 10, 0), -1, 0),
        ((127, 126, 0, 0, 0, 0, 0, 127), 7, 15),
        ((1, 127, 127, 127, 127, 127, 127, 127), 1009, 1),
    )
    words = []
    commands = []
    for vector, cost, command in vectors:
        word = int.from_bytes(bytes(vector), "little")
        assert app.score(word) == cost and app.post(cost) == command
        words.append(word)
        commands.append(command)
    blocks = (tuple(words) * 16, tuple(words[::-1]) * 16)
    outputs = (tuple(commands) * 16, tuple(commands[::-1]) * 16)
    order = (0, 0, 1, 0, 1, 1, 1, 0)
    payload = ((), tuple(((), blocks[i]) for i in order))
    assert app.special(payload) == tuple(outputs[i] for i in order)
    verify(payload)


def single_bin():
    # Sweep every (height, clearance) with the remaining clearances zero.
    words = tuple(
        height | (room << (8 * (1 + (height + room) % 7)))
        for height in range(1, 128)
        for room in range(128)
    )
    frames = tuple(((), words[i:i + 508]) for i in range(0, len(words), 508))
    assert verify(((), frames)) == (16256, 16256, 0)


def one_edit_switches(payload):
    """Compare equal-height previews at a fixed queue position across polls."""
    _, frames = payload
    edits = switches = 0
    for (_, before), (_, after) in zip(frames, frames[1:]):
        for old, new in zip(before, after):
            delta = old ^ new
            if delta & 255 or delta.to_bytes(8, "little").count(0) != 7:
                continue
            edits += 1
            first = oracle(old)[1] & 7
            second = oracle(new)[1] & 7
            if first and second and first != second:
                switches += 1
    return edits, switches


def main():
    name = app.label()
    assert type(name) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,60}", name)
    hand_example()
    single_bin()
    previous = None
    for seed in (1, 2):
        cases = app.cases(seed)
        assert type(cases) is dict and tuple(cases) == ("ordinary", "adverse")
        assert cases == app.cases(seed)
        assert cases["ordinary"] != cases["adverse"]
        for kind, payload in cases.items():
            if previous is not None:
                assert payload != previous[kind]
            count, distinct, ties = verify(payload)
            print(seed, kind, "positions", count, "distinct", distinct, "tied best", ties)
            if kind == "ordinary":
                edits, switches = one_edit_switches(payload)
                print("single clearance edits", edits, "bin switches", switches)
        previous = cases
    assert app.label() == name
    print("PASS including hand vectors and all 16256 height and single-bin clearance pairs")


if __name__ == "__main__":
    main()
