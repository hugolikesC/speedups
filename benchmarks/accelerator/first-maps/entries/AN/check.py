"""Independent arithmetic checks for packed map tile keys."""

import application


def expected(item):
    location, kind = divmod(item, 16)
    band, east = divmod(location, 4096)
    park, north = divmod(band, 4096)
    north -= north % 64
    east -= east % 64
    return ((park * 4096 + north) * 4096 + east) * 16 + kind


def check(items):
    answers = application.fast(items)
    assert type(answers) is tuple and len(answers) == len(items)
    for item, answer in zip(items, answers):
        single = application.convert(item)
        assert type(answer) is int and type(single) is int
        assert 0 <= answer < 2**62
        assert answer == single == expected(item)


def main():
    title = application.label()
    assert type(title) is str and 1 <= len(title) <= 60
    assert title.isascii() and title.isprintable() and "|" not in title

    # Park zero at (63, 63) rounds to (0, 0) and keeps type 15.
    # Park one at east 130, north 127 rounds to east 128, north 64.
    edges = (0, 15, 4_129_791, 4_195_329, (1 << 28) + 127 * 65536 + 130 * 16 + 6)
    answers = (0, 15, 15, 4_195_329, 272_631_814)
    assert tuple(map(application.convert, edges)) == answers
    assert application.fast(edges) == answers
    check(())
    check(edges + (10**12, 10**12 - 1, 1 << 39, (1 << 28) - 1))
    check(tuple((y << 16) + (x << 4) + kind
                for y in (0, 63, 64, 65, 4095)
                for x in (0, 63, 64, 65, 4095)
                for kind in range(16)))

    for n in (0, 1, 3, 4, 5, 255, 256, 257, 8192):
        a, b = (application.unique(seed, n) for seed in (1, 2))
        assert not n or a != b
        for seed, items in ((1, a), (2, b)):
            assert type(items) is tuple and len(items) == len(set(items)) == n
            assert items == application.unique(seed, n)
            assert all(type(i) is int and 0 <= i <= 10**12 for i in items)
            check(items)
            check(items[1::2] + items[::2])
        check(a[::-1] + b + a[:12] * 3 + b[::-1][:20])
    check((a[0],) * 8192)
    print("Map tile checks passed.")


if __name__ == "__main__":
    main()
