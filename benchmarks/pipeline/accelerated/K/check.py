"""Compare every full byte string to the compact JSON reference."""
from hashlib import sha256
import json
import re

from stream import cases


def _reference(names, values):
    rows = sorted(zip(names, values))
    return (json.dumps(rows, ensure_ascii=True, allow_nan=False, separators=(",", ":"))
            + "\n").encode("ascii")


def _verify(names, frames, factory):
    # Two independent layouts see the same data in opposite field orders.
    first, other = factory(names), factory(names[::-1])
    replies = []
    for values in frames:
        expected = _reference(names, values)
        actual = first.encode(values)
        swapped = other.encode(values[::-1])
        assert type(actual) is bytes and type(swapped) is bytes
        assert actual == expected == swapped
        replies.append(actual)

    fresh = factory(names)
    for values, saved in zip(reversed(frames), reversed(replies)):
        replayed = fresh.encode(values)
        assert type(replayed) is bytes and saved == _reference(names, values) == replayed
    return replies


def _scalar(v):
    return (v is None or (type(v) is str and len(v) <= 2048)
            or (type(v) is int and -10**18 <= v <= 10**18))


def _check(seed, title, sample):
    assert type(sample) is tuple
    names, frames, factory = sample
    width = len(names)
    assert type(names) is tuple and 4 <= width == len(set(names)) <= 800
    assert all(type(k) is str and len(k) <= 2048 for k in names)
    assert type(frames) is list and 40 <= len(frames) <= 200
    assert 1000 <= width * len(frames) <= 30000
    assert callable(factory)
    for values in frames:
        assert type(values) is tuple and len(values) == width and all(map(_scalar, values))
        for i in range(0, width, 3):
            place, eta, state = values[i:i + 3]
            assert type(place) is str and place
            if state == "HOLD":
                assert eta is None
            elif state == "AT_DOCK":
                assert eta == 0
            elif state == "DUE":
                assert 1 <= eta <= 5
            else:
                assert state in ("EN_ROUTE", "DELAYED") and eta > 5

    for column in range(3):
        assert any(a[column::3] != b[column::3] for a, b in zip(frames, frames[1:]))
    replies = _verify(names, frames, factory)
    size = sum(map(len, replies))
    assert size < 4 * 1024**2
    changed = [sum(a != b for a, b in zip(prev, curr))
               for prev, curr in zip(frames, frames[1:])]
    changes = sum(changed)
    print(f"{title} seed {seed} | {width} labels x {len(frames)} frames | {size} bytes"
          f" | {changes}/{width * len(changed)} cells changed | {changed.count(0)} repeats")
    print(f"  SHA256 {sha256(b''.join(replies)).hexdigest()}")


def _edges(factory, width):
    # Two distinct labels below have exactly the same escaped JSON spelling.
    labels = ("\U00010000", "\ud800\udc00", "zone-2", "zone-10", 'a"b', "%s{0}",
              "🚚" * 2048, "\n\\", "\x00")
    tricky = ('"\\/\b\f\n\r\t\x00\x1f\x7f', 10**18, -10**18, "0", 0, None,
              "null", "é e\u0301 \u2028 🚚 \ud800x\udfff", "\U0010ffff" * 2048)
    names = labels[:width] + tuple(f"slot-{i}" for i in range(9, width))
    original = tuple(tricky[i] if i < 9 else i for i in range(width))
    current = list(original)
    frames = [original, tuple(current)]
    # Edit both sides of block boundaries, then return to the initial tuple.
    order = sorted(range(width), key=names.__getitem__)
    for i in (0, 17, 18, width - 1):
        if i < width:
            for v in (10, 9, 0, None, 0, "0", -1, -2):
                current[order[i]] = v
                frames.append(tuple(current))
    frames.append(original)
    _verify(names, frames, factory)


def _evict(factory, width):
    names = tuple(f"slot-{i:03d}" for i in range(width))
    frames = [tuple(f"Gate {i + j}" for j in range(width))
              for i in range(0, max(600, width * 2), width)]
    frames.extend([frames[0], frames[0], frames[-1]])
    _verify(names, frames, factory)


def main():
    for seed in (1, 2):
        samples = cases(seed)
        assert type(samples) is dict and set(samples) == {"route-carousel", "dock-wall"}
        for title, sample in samples.items():
            assert re.fullmatch("[a-z]+(-[a-z]+)+", title)
            _check(seed, title, sample)
        assert samples == cases(seed)
    panel = samples["route-carousel"][2]
    wall = samples["dock-wall"][2]
    _edges(panel, 9)
    _evict(panel, 9)
    for width in (4, 17, 18, 19, 36, 37):
        _edges(wall, width)
    _evict(wall, 37)
    _evict(wall, 800)
    print("OK")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    main()
