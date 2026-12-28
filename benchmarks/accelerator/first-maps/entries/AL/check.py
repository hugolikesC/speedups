"""Check ASCII key generation, canonical spelling and ordered bulk conversion."""

from application import convert, fast, label, unique


def reference(key):
    return "".join(chr(ord(ch) - 32) if "a" <= ch <= "z" else ch for ch in key)


def verify(items):
    expected = tuple(map(reference, items))
    single = tuple(map(convert, items))
    bulk = fast(items)
    assert type(bulk) is tuple
    assert all(type(s) is str and len(s) <= 128 for s in single)
    assert all(type(s) is str and len(s) <= 128 for s in bulk)
    assert bulk == single == expected


def main():
    name = label()
    assert type(name) is str and name.isascii() and name.isprintable()
    assert 1 <= len(name) <= 60 and "|" not in name
    first = unique(1, 4)
    assert first[0] == "ceramics.0001.0001.front"
    assert convert(first[0]) == "CERAMICS.0001.0001.FRONT"
    assert convert(first[2]) == "CERAMICS.0001.0001.DETAIL01"
    assert convert(unique(2, 2)[1]) == "PRINTS.0002.0001.BACK"
    assert convert(unique(1, 44)[43]) == "CERAMICS.0001.0011.DETAIL02"
    verify(())
    for seed in (1, 2):
        for size in (0, 1, 3, 17, 127, 128, 129, 8192):
            keys = unique(seed, size)
            assert type(keys) is tuple and len(keys) == len(set(keys)) == size
            assert keys == unique(seed, size)
            for key in keys:
                assert type(key) is str and 1 <= len(key) <= 96
                assert key.isascii() and key.isprintable()
            verify(keys)
            verify(keys[::-1])
    a, b = unique(1, 256), unique(2, 256)
    assert a != b
    mixed = a[1::2] + b[::-2] + a[::2] + b[-2::-2]
    verify(mixed)
    verify(mixed[::3] + mixed[1::3] + mixed[2::3])
    verify((a[0],) * 8192)
    verify((a[0],) * 127 + (b[0],) + (a[0],) * 128)
    verify((a[:4] + b[:4]) * 32)
    verify((a[:4] + b[:5]) * 32)
    verify(a[:2] * 16 + mixed)
    verify(mixed + b[:1] * 400)
    print("All image key checks passed.")


if __name__ == "__main__":
    main()
