"""Check the snapshot generator and both counting paths."""

from application import convert, fast, label, unique


def count_hooks(mask):
    return sum((mask >> position) & 1 for position in range(32))


def check_batch(items):
    expected = tuple(map(convert, items))
    actual = fast(items)
    assert type(actual) is tuple
    assert all(type(x) is int for x in actual)
    assert all(type(x) is int for x in expected)
    assert actual == expected == tuple(map(count_hooks, items))


def snapshots(seed):
    items = unique(seed, 8192)
    for n in (0, 1, 7, 32, 259, 8191, 8192):
        sample = unique(seed, n)
        assert type(sample) is tuple and len(sample) == n
        assert sample == items[:n] == unique(seed, n)
        assert all(type(x) is int and 0 <= x <= 0xFFFFFFFF for x in sample)
        assert len(set(sample)) == n
    for before, after in zip(items, items[1:]):
        changed = before ^ after
        assert changed > 0 and changed & (changed - 1) == 0
    check_batch(items)
    check_batch(items[:7])
    check_batch(items[::2] + items[1::2])
    return items


def main():
    name = label()
    assert type(name) is str and 1 <= len(name) <= 60
    assert name.isascii() and name.isprintable() and "|" not in name
    # Hooks 0, 3 and 31 are occupied in the third snapshot.
    masks = (0, 1, 0x80000009, 0xAAAAAAAA, 0xFFFFFFFF)
    answers = (0, 1, 3, 16, 32)
    assert tuple(map(convert, masks)) == fast(masks) == answers
    check_batch(masks)
    check_batch(())
    a, b = snapshots(1), snapshots(2)
    assert a != b
    check_batch(a[::-1])
    check_batch((a[-1],) * 8192)
    check_batch((a[4], b[0], b[-1], a[4], b[0], a[0]) * 13)
    check_batch(b[::2] + a[1::2])
    print("Snapshot and conversion checks passed")


if __name__ == "__main__":
    main()
