"""Check generated orders, direct evaluation and a separate length recurrence."""

import application as app


def verify(items, expected=None):
    direct = tuple(map(app.convert, items))
    fast = app.fast(items)
    assert type(fast) is tuple
    assert all(type(x) is int and 0 <= x < 2**62 for x in direct)
    assert all(type(x) is int for x in fast)
    assert fast == direct
    if expected is not None:
        assert direct == expected


def generated(seed):
    full = app.unique(seed, 8192)
    for n in (0, 1, 7, 31, 32, 33, 217, 8192):
        batch = app.unique(seed, n)
        assert type(batch) is tuple and len(batch) == n
        assert len(set(batch)) == n and batch == full[:n]
        assert batch == app.unique(seed, n)
        assert all(type(x) is int and 0 <= x <= 10**12 for x in batch)
        verify(batch)
    return full


def recurrence():
    # Either discard one unit of length or make a complete final strip.
    orders = []
    expected = []
    for w in range(37):
        best = [0]
        for h in range(1, 38):
            value = best[h - 1]
            if h >= 2:
                value = max(value, best[h - 2] + w // 3)
            if h >= 3:
                value = max(value, best[h - 3] + w // 2)
            best.append(value)
        for h, count in enumerate(best):
            for scale in (1, 73, 100):
                width = w * scale + scale - 1
                length = h * scale + scale // 2
                code = 0 if scale == 100 else scale
                orders.append(int(f"{width:04d}{length:04d}{code:04d}"))
                expected.append(count)
    verify(tuple(orders), tuple(expected))


def main():
    name = app.label()
    assert type(name) is str and 1 <= len(name) <= 60
    assert name.isascii() and name.isprintable() and "|" not in name
    verify((), ())
    # 400 by 500 with scale 100 fits one tall strip of two and one short of one.
    assert app.convert(40_005_000_100) == 3
    # 1149 by 703 fits one tall strip of five plus two short strips of three.
    verify((114_907_030_100, 60_010_000_000, 20_004_000_100, 30_001_000_100),
           (11, 10, 1, 0))
    recurrence()
    a, b = generated(1), generated(2)
    assert a != b
    verify(a[::-1])
    verify(b[1::2] + b[::2])
    mixed = a[:13] + b[-10:] + a[3:6]
    verify(mixed)
    verify(mixed * 17)
    verify((b[0],) * 8192)
    verify(mixed[::-1])
    print("All panel yield checks passed")


if __name__ == "__main__":
    main()
