"""Check the cue format and count samples strictly before each boundary."""

from application import convert, fast, label, unique


def milliseconds(stamp):
    parts = stamp.split("_")
    assert tuple(map(len, parts)) == (2, 2, 2, 3)
    assert all(p.isdigit() for p in parts)
    h, m, s, fraction = map(int, parts)
    assert m < 60 and s < 60
    return h * 3600000 + m * 60000 + s * 1000 + fraction


def expected(cue):
    assert type(cue) is bytes and 1 <= len(cue) <= 96
    assert all(32 <= b <= 126 for b in cue)
    header, window = cue.decode("ascii").split("@")
    parts = header.split("x")
    assert tuple(map(len, parts)) == (6, 1, 2)
    assert all(p.isdigit() for p in parts)
    rate, channels, depth = map(int, parts)
    assert rate > 0 and channels > 0 and depth in (16, 24, 32)
    start, stop = map(milliseconds, window.split("-"))
    assert start < stop
    # The last sample strictly before zero has the sentinel index -1.
    before_start = (start * rate - 1) // 1000
    before_stop = (stop * rate - 1) // 1000
    return (before_stop - before_start) * depth * channels // 8


def compare(items):
    reference = tuple(map(convert, items))
    assert all(type(x) is int and 0 < x < 2**62 for x in reference)
    result = fast(items)
    assert type(result) is tuple and all(type(x) is int for x in result)
    assert result == reference
    return result


def hand_cases():
    cases = (
        (b"048000x2x24@00_04_30_500-00_04_32_125", 468000),
        (b"044100x2x16@00_00_00_000-00_00_00_001", 180),
        (b"044100x2x16@00_00_00_001-00_00_00_002", 176),
        (b"044100x2x16@00_59_59_999-01_00_00_001", 356),
        (b"048000x6x24@00_03_59_975-00_04_00_025", 43200),
        (b"022050x1x16@00_00_00_001-00_00_00_021", 882),
        (b"192000x2x24@00_00_00_000-02_30_00_000", 10368000000),
    )
    cues, sizes = zip(*cases)
    assert tuple(map(expected, cues)) == sizes
    assert compare(cues) == sizes
    assert compare(cues[::-1] + cues) == sizes[::-1] + sizes
    assert compare((cues[0],) * 100) == (468000,) * 100


def generated(seed):
    full = unique(seed, 8192)
    for n in (0, 1, 3, 19, 257, 8192):
        items = unique(seed, n)
        assert type(items) is tuple and len(items) == len(set(items)) == n
        assert items == unique(seed, n) == full[:n]
        assert compare(items) == tuple(map(expected, items))
    compare(full[1::2] + full[::2])
    compare(full[::-1])
    return full


if __name__ == "__main__":
    name = label()
    assert type(name) is str and 1 <= len(name) <= 60
    assert name.isascii() and name.isprintable() and "|" not in name
    hand_cases()
    a = generated(1)
    b = generated(2)
    assert a != b
    mix = a[::7] + b[::-5] + a[::7] + b[::2]
    first = compare(mix)
    compare(mix[::-1])
    assert first == tuple(map(expected, mix))
    print("Cue checks passed")
