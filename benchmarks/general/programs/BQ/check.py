"""Differential, boundary and serialization checks for the byte-frame trial."""

from collections import Counter

from trial import _factor, cases, direct, label, optimized, strong


def reference(payload):
    kind, frames = payload
    results = []
    x = v = 0
    text = b""
    for data in frames:
        if kind == "motion":
            n = len(data)
            x += n * v + sum((n - i) * (b - 128) for i, b in enumerate(data))
            v += sum(b - 128 for b in data)
            results.append((v, x))
        elif kind == "palette":
            bins = Counter(data)
            results.append(tuple(bins[c] for c in range(16)))
        else:
            text += data
            rows = text.split(b"\n")
            results.append((len(rows) - 1, len(rows[-1]), max(map(len, rows))))
    return tuple(results)


def validate(value, depth=0):
    assert depth <= 12
    if type(value) is tuple:
        for part in value:
            validate(part, depth + 1)
    elif type(value) is int:
        assert value.bit_length() <= 256
    elif type(value) is str:
        assert value.isascii()
    else:
        assert type(value) is bytes


def compare(payload):
    validate(payload)
    expected = reference(payload)
    assert len(repr(payload)) < 1 << 20 and len(repr(expected)) < 1 << 20
    replies = direct(payload), strong(payload), optimized(payload)
    for reply in replies:
        validate(reply)
        assert reply == expected, payload[0]
    return replies, expected


def discovery(frames):
    hits = offered = reduced = 0
    for frame in frames:
        n = len(frame)
        plan = _factor(frame)
        if n >= 1024:
            limit = min(512, (n - 128) // 4)
            start = frame.find(frame[64:96], 65, 96 + limit)
            if start >= 0:
                width = start - 64
                offered += ((n - 128) // width - 1) * width
        if plan is None:
            reduced += n
        else:
            left, tile, count, right = plan
            assert count >= 4 and left + tile * count + right == frame
            hits += 1
            reduced += len(left) + len(tile) + len(right)
    return sum(map(len, frames)), hits, offered, reduced


def boundaries():
    frames = [b"", b"\n", b"\x02" * 1023, b"\x03" * 1024, b"\n" * 1025]
    assert _factor(frames[2]) is None and _factor(frames[3]) is not None
    for width in (1, 2, 3, 31, 32, 33, 64, 224, 225, 511, 512, 513):
        tile = b"\n" + b"\x01" * (width - 1)
        copies = max(4, (896 + width - 1) // width)
        frame = b"\x00" * 64 + tile * copies + b"\x02" * (63 + width)
        plan = _factor(frame)
        assert (plan is not None) == (width <= 512)
        end = 64 + width * copies
        # Mutate the last verified byte, then the first untouched byte.
        for i in (end - 1, end):
            edited = frame[:i] + bytes((frame[i] ^ 7,)) + frame[i + 1:]
            assert (_factor(edited) is not None) == (width <= 512 and i == end)
            frames.append(edited)
        frames.append(frame)
    # An early false match hides a true, longer period.
    misleading = (b"\x01" * 80 + b"\x03" * 4) * 20
    frames.append(b"\x00" * 64 + misleading + b"\x00" * 64)
    assert _factor(frames[-1]) is None
    discovery(frames)
    for kind in ("motion", "palette", "lines"):
        compare((kind, ()))
        compare((kind, tuple(frames)))
    compare(("motion", (b"\x80" * 1200, b"\xff" * 2300, bytes(range(256)) * 10)))
    compare(("lines", (b"prior", b"x" * 64 + b"abc\ndefgh" * 150 + b"y" * 64,
                       b"\n\n", b"no-break" * 160, b"")))
    assert optimized(("motion", (bytes((130, 127)) * 512,))) == ((512, 263168),)


def main():
    names = label()
    assert type(names) is tuple and len(set(names)) == len(names) == 4
    assert all(type(x) is str and x.isascii() and 0 < len(x) <= 80 for x in names)
    saved = []
    previous = None
    print("seed case bytes hits offered_pairs reducer_bytes")
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("first", "second", "third", "adverse")
        for name, payload in jobs.items():
            if previous is not None:
                assert payload != previous[name]
            saved.append(compare(payload))
            print(seed, name, *discovery(payload[1]))
        assert jobs == cases(seed)
        previous = jobs
    boundaries()
    for replies, expected in saved:
        assert all(value == expected for value in replies)
    print("Complete ordered replies and boundary cases passed.")


if __name__ == "__main__":
    main()
