"""Independent byte checks for eight-lane controller and trigger snapshots."""

import json
from itertools import product

from stream import cases


def _wire(names, values):
    return (json.dumps(sorted(zip(names, values)), ensure_ascii=True, allow_nan=False,
                       separators=(",", ":")) + "\n").encode("ascii")


def _compare(names, frames, factory):
    expected = [_wire(names, values) for values in frames]
    writer = factory(names)
    other = factory(names[::-1])
    retained = []
    for i, values in enumerate(frames):
        reply = writer.encode(values)
        assert type(reply) is bytes and reply == expected[i], i
        retained.append(reply)

        # A different label layout and playback direction share no writer state.
        backwards = other.encode(frames[-1 - i][::-1])
        assert type(backwards) is bytes and backwards == expected[-1 - i], i

    # Replay backwards with freshly built tuples and a cold second writer.
    fresh = factory(names)
    for values, want in zip(reversed(frames), reversed(expected)):
        clone = tuple(list(values))
        assert writer.encode(clone) == fresh.encode(clone) == want
    assert retained == expected
    return writer, sum(map(len, expected))


def _check_case(key, sample):
    assert type(sample) is tuple and len(sample) == 3
    names, frames, factory = sample
    assert type(names) is tuple and len(set(names)) == len(names) == 8
    assert all(type(n) is str and len(n) <= 2048 for n in names)
    assert type(frames) is list and 40 <= len(frames) <= 200
    assert 1000 <= len(names) * len(frames) <= 30000 and callable(factory)
    ceiling = 127 if key == "filter-motion" else 1
    for values in frames:
        assert type(values) is tuple and len(values) == 8
        assert all(type(x) is int and 0 <= x <= ceiling for x in values)
    writer, size = _compare(names, frames, factory)
    assert size < 4 * 1024 * 1024
    distinct = len(set(frames))
    if key == "filter-motion":
        assert len(frames) == 192
        for a, b in zip(frames, frames[1:]):
            assert all(x != y for x, y in zip(a, b))
    else:
        assert len(frames) == 160 and frames[:16] == frames[16:32]
        assert all(set(lane) == {0, 1} for lane in zip(*frames))
        assert all(not (v[2] and v[3]) for v in frames)
        assert len(writer) == distinct < len(frames)
    print(f"{key}  {len(frames)} frames  {distinct} unique  {size} bytes")


def _edges(controls, triggers):
    # The final two distinct names have identical JSON escapes.
    names = ('B "kit"', "\t\x00", "%d\\", "Ω", "", "\ud800", "\U0001d11e", "\ud834\udd1e")
    assert len(set(names)) == 8 and json.dumps(names[-2]) == json.dumps(names[-1])
    patterns = list(product((0, 1), repeat=8))
    table, _ = _compare(names, patterns, triggers)
    assert len(table) == 256

    # Each lane independently passes through all decimal widths and values.
    sweep = [tuple((n + 23 * i) % 128 for i in range(8)) for n in range(128)]
    assert all(set(lane) == set(range(128)) for lane in zip(*sweep))
    _compare(names, sweep + [(0,) * 8, (127,) * 8], controls)
    long_names = ("%" * 2048, *names[1:])
    _compare(long_names, [(0, 9, 10, 99, 100, 127, 1, 126)], controls)
    _compare(long_names, [(0,) * 8, (1,) * 8], triggers)


def main():
    for seed in (1, 2):
        streams = cases(seed)
        assert type(streams) is dict and set(streams) == {"filter-motion", "drum-triggers"}
        print(f"seed {seed}")
        for key, sample in streams.items():
            _check_case(key, sample)
        assert cases(seed) == streams
    _edges(streams["filter-motion"][2], streams["drum-triggers"][2])
    print("all trigger masks and controller values passed")


if __name__ == "__main__":
    main()
