"""Check printable tags, hand-worked labels and exact batch replies."""

import application


def batch(items):
    before = tuple(x for x in items)
    actual = application.fast(items)
    assert type(actual) is tuple
    assert all(type(x) is bytes and 1 <= len(x) <= 128 for x in actual)
    assert actual == tuple(map(application.convert, items))
    assert before == items


def check():
    title = application.label()
    assert type(title) is str and 1 <= len(title) <= 60 and "|" not in title
    assert all(32 <= ord(c) <= 126 for c in title)
    sample = (b"Park 0312/Bike rack 000127", b"Park 0019/Gate 010500",
              b"Park 0120/Picnic table 000030", b"Park 1999/Map board 999999")
    expected = (b"PARK-0312-BIKE-RACK-000127", b"PARK-0019-GATE-010500",
                b"PARK-0120-PICNIC-TABLE-000030", b"PARK-1999-MAP-BOARD-999999")
    assert tuple(map(application.convert, sample)) == expected
    assert application.fast(sample) == expected
    batch(())
    batch(sample[:1])
    batch(sample[:3])
    batch(sample[:1] * 200)
    batch(sample * 80)
    for size in (0, 1, 2, 4, 31, 32, 33, 127, 128, 8192):
        groups = []
        for seed in (1, 2):
            items = application.unique(seed, size)
            assert type(items) is tuple and len(items) == len(set(items)) == size
            assert items == application.unique(seed, size)
            assert all(type(x) is bytes and 1 <= len(x) <= 96 and
                       all(32 <= b <= 126 for b in x) for x in items)
            assert all(type(application.convert(x)) is bytes for x in items)
            batch(items)
            batch(items[1::2] + items[::2])
            groups.append(items)
        left, right = groups
        assert not size or left != right
        batch(left[:17] + right[::-1] + left[:17])
        batch(left[:2] * 16 + right)
        batch((left[:5] + right[:6]) * 20)


if __name__ == "__main__":
    check()
