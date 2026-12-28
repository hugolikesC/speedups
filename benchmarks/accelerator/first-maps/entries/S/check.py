"""Check fixture generation, scoring and the order of complete replies."""

import application


def require(ok, label):
    if not ok:
        raise AssertionError(label)


def reference(item):
    home, away = divmod(item % 256, 16)
    margin = home % 8 - away % 8
    if margin == 0:
        return 1
    return 3 if margin > 0 else 0


def compare(items, expected=None):
    if expected is None:
        expected = tuple(map(reference, items))
    direct = tuple(map(application.convert, items))
    fast = application.fast(items)
    for name, reply in (("convert", direct), ("fast", fast)):
        require(type(reply) is tuple, (name, "container"))
        require(all(type(value) is int for value in reply), (name, "element type"))
        require(reply == expected, (name, "points or order", len(items)))
    return len(items)


def main():
    name = application.label()
    require(type(name) is str and 1 <= len(name) <= 60 and name.isascii()
            and name.isprintable() and "|" not in name, "label")

    # Both review flags are ignored. For instance, 0x03B3 is a 3-3 draw.
    records = (0x0172, 0x0215, 0x03B3, 0x04E3, 0x051E, 0x06FF, 0x0707, 0x0870)
    points = (3, 0, 1, 3, 0, 1, 0, 3)
    checked = compare((), ()) + compare(records, points)
    checked += compare(records * 3, points * 3)
    checked += compare((records[2],) * 80, (1,) * 80)

    # Exhaust both goal counts and flag combinations under two headers.
    low = tuple(range(256))
    high = tuple(10**12 - 256 + byte for byte in low)
    checked += compare(low + high[::-1] + (10**12,))

    large = []
    for seed in (1, 2):
        for n in (0, 1, 7, 15, 16, 17, 63, 255, 256, 8192):
            items = application.unique(seed, n)
            require(type(items) is tuple and len(items) == n, "generation size")
            require(all(type(x) is int and 0 <= x <= 10**12 for x in items), "item")
            require(len(set(items)) == n, "distinct records")
            require(items == application.unique(seed, n), "determinism")
            if n == 256:
                require({item % 256 for item in items} == set(low), "full score cycle")
            checked += compare(items)
        large.append(items)

    a, b = large
    require(a != b, "seed variation")
    checked += compare(a[1::2] + a[::2])
    checked += compare(b[::-1])
    mixed = a[::43] + b[::29]
    checked += compare(mixed + mixed[::-1])
    checked += compare((a[0], b[2], b[2], a[9], a[0]) * 73)
    print("PASS", checked, "fixture positions including every score byte")


if __name__ == "__main__":
    main()
