"""Bounded exact checks for the offline swatch comparison."""

from bisect import bisect_right
import re

import workload


_SQUARES = tuple(d * d for d in range(1, 101))


def integer(x):
    assert type(x) is int and abs(x) < 2**63


def pair(x):
    assert type(x) is tuple and len(x) == 2
    return x


def direct(item):
    integer(item)
    value = workload.score(item)
    integer(value)
    badge = workload.post(value)
    integer(badge)
    # Decode separately and count the distance thresholds already crossed.
    r, g, b = (item % (1 << 24)).to_bytes(3, "big")
    distance = (r - 64)**2 + 2 * (g - 140)**2 + (b - 144)**2
    assert value == distance
    assert badge == 100 - bisect_right(_SQUARES, distance)
    return badge


def check(payload):
    initial, frames = pair(payload)
    assert type(initial) is tuple and initial == ()
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    assert len(repr(payload).encode("ascii")) <= 1 << 20
    expected = []
    seen = set()
    count = 0
    for frame in frames:
        changes, items = pair(frame)
        assert type(changes) is tuple and changes == ()
        assert type(items) is tuple and 8 <= len(items) <= 2048
        expected.append(tuple(map(direct, items)))
        count += len(items)
        seen.update(items)
    assert 1024 <= count <= 24000
    expected = tuple(expected)

    result = workload.special(payload)
    assert type(result) is tuple and len(result) == len(frames)
    assert len(repr(result).encode("ascii")) <= 1 << 20
    for values, want in zip(result, expected):
        assert type(values) is tuple and len(values) == len(want)
        for value in values:
            integer(value)
        assert values == want
    # Change the order of the cache warm-up, then check the saved replies.
    assert workload.special(((), frames[::-1])) == expected[::-1]
    assert workload.special(payload) == result == expected
    print(len(frames), "frames,", count, "items,", len(seen), "distinct inputs")
    return result


def edges():
    hand = (0x408C90, 0x438C94, 0x408F90, 0xA38C90,
            0xA48C90, 0x408C91, 0, 0x408C90)
    red = tuple((c << 16) | 0x8C90 for c in range(256))
    green = tuple(0x400090 | (c << 8) for c in range(256))
    blue = tuple(0x408C00 | c for c in range(256))
    corners = tuple((r << 16) | (g << 8) | b
                    for r in (0, 255) for g in (0, 255) for b in (0, 255))
    signed = (-(2**63 - 1), -1, 2**63 - 1, (1 << 55) + hand[0],
              hand[0] - (1 << 24), -2, 1 << 24, 0)
    shelves = (hand, red, green, blue, corners, signed, red[::-1],
               hand * 64, hand * 64, blue, green, corners)
    actual = check(((), tuple(((), shelf) for shelf in shelves)))
    assert actual[0] == (100, 95, 96, 1, 0, 99, 0, 100)
    assert actual[4] == (0,) * 8
    assert actual[5][3:5] == (100, 100)
    for square in _SQUARES:
        for x in (square - 1, square, square + 1):
            assert workload.post(x) == 100 - bisect_right(_SQUARES, x)


def main():
    label = workload.label()
    assert type(label) is str and re.fullmatch(r"[a-zA-Z0-9 -]{1,60}", label)
    previous = None
    for seed in (1, 2):
        streams = workload.cases(seed)
        assert type(streams) is dict and tuple(streams) == ("ordinary", "adverse")
        assert all(type(key) is str for key in streams)
        assert streams == workload.cases(seed)
        assert streams["ordinary"] != streams["adverse"]
        for name, payload in streams.items():
            if previous is not None:
                assert previous[name] != payload
            print("Seed", seed, name, end=" ")
            check(payload)
        assert streams == workload.cases(seed)
        assert workload.label() == label
        previous = streams
    edges()
    print("All checks passed")


if __name__ == "__main__":
    main()
