"""Contract checks for the complete ordered editor output."""

import re

import workload


def integer(x):
    assert type(x) is int and abs(x) < 2**63


def size_bound(value):
    text = repr(value)
    assert text.isascii() and len(text) <= 2**20


def check_payload(payload):
    assert type(payload) is tuple and len(payload) == 2
    initial, frames = payload
    assert type(initial) is tuple and initial == ()
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    total = 0
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        assert type(changes) is tuple and changes == ()
        assert type(items) is tuple and 8 <= len(items) <= 2048
        total += len(items)
        for tile in items:
            integer(tile)
            assert 0 <= tile <= 0xffffffff
    assert 1024 <= total <= 24000
    size_bound(payload)
    return total


def direct(payload):
    answers = []
    for _, items in payload[1]:
        row = []
        for tile in items:
            value = workload.score(tile)
            integer(value)
            assert 0 <= value <= 256
            shade = workload.post(value)
            integer(shade)
            assert 0 <= shade <= 15
            row.append(shade)
        answers.append(tuple(row))
    return tuple(answers)


def exact(actual, expected):
    assert type(actual) is tuple and len(actual) == len(expected)
    for row, expected_row in zip(actual, expected):
        assert type(row) is tuple and len(row) == len(expected_row)
        for x in row:
            integer(x)
        assert row == expected_row
    size_bound(actual)


def pack(*corners):
    return int.from_bytes(bytes(corners), "little")


def hand_check():
    # Flat, aligned, tilted away, mirrored side slopes, grazing light,
    # shadow and a translated copy of the aligned slope.
    tiles = (pack(0, 0, 0, 0), pack(8, 0, 0, 0), pack(0, 0, 8, 0),
             pack(0, 8, 0, 0), pack(0, 0, 0, 8), pack(0, 0, 16, 0),
             pack(0, 0, 255, 0), pack(28, 20, 20, 20))
    scores = (209, 256, 85, 170, 170, 0, 0, 256)
    shades = (13, 15, 5, 10, 10, 0, 0, 15)
    assert tuple(map(workload.score, tiles)) == scores
    assert tuple(map(workload.post, scores)) == shades
    frames = tuple(((), (tiles[j:] + tiles[:j]) * 16) for j in range(8))
    expected = tuple((shades[j:] + shades[:j]) * 16 for j in range(8))
    payload = (), frames
    check_payload(payload)
    exact(direct(payload), expected)
    exact(workload.special(payload), expected)


def boundaries():
    # Both extremes of the byte fields, including the last table address.
    frames = []
    for nw, se in ((0, 255), (0, 16), (0, 15), (255, 0), (255, 255)):
        frames.append(((), tuple(pack(nw, i, se, 0) for i in range(256))))
        frames.append(((), tuple(pack(nw, 0, se, i) for i in range(256))))
    payload = (), tuple(frames)
    check_payload(payload)
    expected = direct(payload)
    for left, right in zip(expected[::2], expected[1::2]):
        assert left == right
    exact(workload.special(payload), expected)
    assert all(workload.post(x) == min(15, x // 16) for x in range(257))


def check_case(seed, name, payload):
    total = check_payload(payload)
    assert 3000 <= total <= 8000
    expected = direct(payload)
    actual = workload.special(payload)
    exact(actual, expected)
    frames = payload[1]

    # Re-evaluate shorter and reordered sessions, then check saved replies.
    exact(workload.special(((), frames[:8])), expected[:8])
    exact(workload.special(((), frames[::-1])), expected[::-1])
    exact(actual, expected)

    words = {tile for _, items in frames for tile in items}
    slopes = set()
    for tile in words:
        nw, ne, se, sw = tile.to_bytes(4, "little")
        if nw - se > -16:
            slopes.add((nw - se, abs(ne - sw)))
    print("seed", seed, name, "frames", len(frames), "items", total,
          "distinct tiles", len(words), "lit slope pairs", len(slopes),
          "distinct shades", len({x for row in actual for x in row}))


def main():
    label = workload.label()
    assert type(label) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,60}", label)
    hand_check()
    boundaries()
    earlier = None
    for seed in (1, 2):
        cases = workload.cases(seed)
        assert type(cases) is dict and tuple(cases) == ("ordinary", "adverse")
        assert cases == workload.cases(seed)
        for name, payload in cases.items():
            if earlier is not None:
                assert payload != earlier[name]
            check_case(seed, name, payload)
        assert workload.label() == label and cases == workload.cases(seed)
        earlier = cases
    print("All complete, prefix, reversed and retained replies match.")


if __name__ == "__main__":
    main()
