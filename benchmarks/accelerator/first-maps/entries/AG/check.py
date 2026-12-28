"""Check the gradient generator, dimmer rounding and packet layout."""

import application


def _reference(item):
    packet = []
    for start in (0, 6, 12, 18):
        for offset in (2, 0, 4):
            pos = start + offset
            level = int(item[pos:pos + 2], 16)
            whole, remainder = divmod(level ** 2, 255)
            packet.append(whole + (2 * remainder > 255))
    return bytes(packet)


def _batch(items):
    before = tuple(list(items))
    actual = application.fast(items)
    expected = tuple(map(application.convert, items))
    assert type(actual) is tuple and actual == expected
    assert all(type(value) is bytes and len(value) == 12 for value in actual)
    assert all(type(value) is bytes for value in expected)
    assert items == before
    return actual


def _hand():
    tests = (
        (b"000000" * 4, bytes(12)),
        (b"ffffff" * 4, b"\xff" * 12),
        (b"ff0000" b"00ff00" b"0000ff" b"ffffff",
         bytes((0, 255, 0, 255, 0, 0, 0, 0, 255, 255, 255, 255))),
        (b"804020" * 4, bytes((16, 64, 4)) * 4),
        (b"0B0C7F" * 4, bytes((1, 0, 63)) * 4),
    )
    for item, expected in tests:
        assert application.convert(item) == expected == _reference(item)
        assert _batch((item,)) == (expected,)
    assert _batch(tuple(x for x, _ in tests)) == tuple(v for _, v in tests)
    assert _batch(()) == ()
    assert application.unique(1, 1) == (b"de55129c5050594c8f1747cd",)


def _domain(seed):
    all_cues = application.unique(seed, 8192)
    assert type(all_cues) is tuple and len(all_cues) == len(set(all_cues)) == 8192
    assert all_cues == application.unique(seed, 8192)
    for cue in all_cues:
        assert type(cue) is bytes and len(cue) == 24
        assert all(ch in b"0123456789abcdef" for ch in cue)
        assert application.convert(cue) == _reference(cue)
    for size in (0, 1, 2, 7, 21, 22, 65, 255):
        small = application.unique(seed, size)
        assert type(small) is tuple and small == all_cues[:size]
        _batch(small)
        _batch(small[::-1] + small)
    _batch(all_cues[::2] + all_cues[1::2][::-1])
    return all_cues


def main():
    label = application.label()
    assert type(label) is str and 1 <= len(label) <= 60
    assert label.isascii() and label.isprintable() and "|" not in label
    _hand()
    left, right = _domain(1), _domain(2)
    assert set(left).isdisjoint(right)
    mixed = tuple(cue for pair in zip(left[:512], right[-512:]) for cue in pair)
    saved = _batch(mixed)
    _batch((mixed[-1],) * 8192)
    _batch((mixed[0], mixed[1], mixed[-1]) * 32)
    _batch(mixed[:21] + mixed[:20])
    _batch(mixed[19:55] * 100 + mixed[::13])
    assert _batch(mixed[::-1]) == saved[::-1]

    # Include every possible byte level in all three channels, in bulk.
    levels = tuple((b"%02x%02x%02x" % (i, 255 - i, (i + 47) % 256)) * 4
                   for i in range(256))
    assert _batch(levels) == tuple(map(_reference, levels))
    print("PASS two 8192-cue sets, hand examples, all channel levels and mixed batches")


if __name__ == "__main__":
    main()
