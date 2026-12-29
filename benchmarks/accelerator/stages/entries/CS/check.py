"""Independent physical layout checks and complete batch comparisons."""

import application


def _compare(items, expected=None):
    direct = tuple(map(application.finish, map(application.prepare, items)))
    result = application.fast(items)
    for values in (direct, result):
        assert type(values) is tuple and len(values) == len(items)
        assert all(type(x) is int and 0 <= x <= 10**15 for x in values)
    assert result == direct
    if expected is not None:
        assert result == expected


def _hand():
    # Width 24 and height 33 fit two rows of four and three rows of three.
    cases = (
        (0x323433330001, b"2433", 17),
        (0x33333234FFFF, b"3324", 17),
        (0x303830380002, b"0808", 192),
        (0x393939390000, b"9999", 1),
        (0x303835340003, b"0854", 27),
        (0x333635340004, b"3654", 4),
        (0x333639390005, b"3699", 3),
    )
    for item, tag, count in cases:
        assert application.prepare(item) == tag
        assert application.finish(tag) == count
        _compare((item,), (count,))
    items, _, counts = zip(*cases)
    _compare(items * 3, counts * 3)
    _compare((), ())


def _across(width):
    used = width
    copies = 0
    while used <= 108:
        copies += 1
        used += 1 + width
    return copies


def _physical(width, height):
    # Enumerate both row counts using actual gaps between neighboring rows.
    normal, turned = _across(width), _across(height)
    best = 0
    for i in range(144 // height + 1):
        for j in range(144 // width + 1):
            occupied = i * height + j * width + max(0, i + j - 1)
            if occupied <= 144:
                best = max(best, i * normal + j * turned)
    return best


def _all_sizes():
    items, counts = [], []
    for w in range(8, 100):
        for h in range(8, 100):
            tag = b"%02d%02d" % (w, h)
            item = int.from_bytes(tag + len(items).to_bytes(2, "big"), "big")
            assert application.prepare(item) == tag
            items.append(item)
            counts.append(_physical(w, h))
    _compare(tuple(items), tuple(counts))
    _compare(tuple(reversed(items)), tuple(reversed(counts)))


def _generated(seed):
    pool = application.make(seed, 8192, 8192)
    reference = tuple(map(application.prepare, pool))
    for n, k in ((0, 0), (1, 1), (32, 1), (129, 17), (260, 259),
                 (8192, 1), (8192, 127), (8192, 8192)):
        items = application.make(seed, n, k)
        assert type(items) is tuple and len(items) == len(set(items)) == n
        assert all(type(x) is int and 0 <= x <= 10**15 for x in items)
        assert items == application.make(seed, n, k)
        tags = tuple(map(application.prepare, items))
        assert len(set(tags)) == k
        for i, tag in enumerate(tags):
            assert type(tag) is bytes and len(tag) == 4 and tag.isdigit()
            assert 8 <= int(tag[:2]) <= 99 and 8 <= int(tag[2:]) <= 99
            assert tag == reference[i % k]
        _compare(items)
        _compare(items[1::2] + items[::2][::-1])
    return pool


def main():
    label = application.label()
    assert type(label) is str and label.isascii() and label.isprintable()
    assert 1 <= len(label) <= 60 and "|" not in label
    _hand()
    _all_sizes()
    a, b = _generated(1), _generated(2)
    assert a != b and application.prepare(a[0]) != application.prepare(b[0])
    _compare(a[::3] + b[1::3] + a[::3])
    _compare((a[-1], b[7], a[-1], b[-2]) * 300)
    print("Passed hand cases, all 8464 sizes in both orders, and seeded batch checks.")


if __name__ == "__main__":
    main()
