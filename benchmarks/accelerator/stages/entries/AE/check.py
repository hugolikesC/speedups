"""Verify the manifest field, displayed weight and complete batch order."""

from decimal import Decimal

import application


def check_text(value):
    assert type(value) is str and 1 <= len(value) <= 120
    assert value.isascii() and value.isprintable()


def check_batch(items):
    codes = tuple(map(application.prepare, items))
    direct = tuple(map(application.finish, codes))
    actual = application.fast(items)
    assert type(actual) is tuple and actual == direct
    for item, code, text, printed in zip(items, codes, direct, actual):
        assert type(item) is int and 1 <= item <= 4_999_500_000
        check_text(code)
        check_text(text)
        check_text(printed)
        complete, extra = divmod(item, 500_000)
        tenths = complete + int(extra != 0)
        assert code == f"{tenths:04d}"
        assert text == str(Decimal(tenths).scaleb(-1)) + " kg"
    return codes


def hand_cases():
    rows = (
        (1, "0001", "0.1 kg"),
        (500_000, "0001", "0.1 kg"),
        (500_001, "0002", "0.2 kg"),
        (5_000_000, "0010", "1.0 kg"),
        (24_500_000, "0049", "4.9 kg"),
        (400 * 300 * 205, "0050", "5.0 kg"),
        (4_999_500_000, "9999", "999.9 kg"),
    )
    for volume, code, label in rows:
        assert application.prepare(volume) == code
        assert application.finish(code) == label
    assert application.fast(tuple(r[0] for r in rows)) == tuple(r[2] for r in rows)
    # The first and last admissible cubic millimetre of every band.
    for first in range(1, 10000, 2000):
        check_batch(tuple(b * 500_000 - d
                          for b in range(first, min(first + 2000, 10000))
                          for d in (499_999, 0)))


def generated():
    sizes = ((0, 0), (1, 1), (32, 1), (31, 7), (129, 17), (512, 512),
             (1001, 499), (8192, 1), (8192, 127), (8192, 8191), (8192, 8192))
    pools = []
    for seed in (1, 2):
        base = application.make(seed, 8192, 8192)
        canonical = tuple(map(application.prepare, base))
        assert len(set(canonical)) == 8192
        for n, k in sizes:
            items = application.make(seed, n, k)
            assert type(items) is tuple and len(items) == len(set(items)) == n
            assert items == application.make(seed, n, k)
            if n:
                assert items != application.make(3 - seed, n, k)
            codes = check_batch(items)
            assert len(set(codes)) == k
            assert all(code == canonical[i % k] for i, code in enumerate(codes))
        pools.append(application.make(seed, 8192, 127))

    a, b = pools
    check_batch(a[::-1])
    check_batch(b[::2] + b[1::2][::-1])
    mixed = a[:2000] + b[-2000:] + a[17:101] * 3
    check_batch(mixed)
    check_batch(mixed[::-1])
    check_batch((a[0],) * 8192)
    check_batch(())


if __name__ == "__main__":
    name = application.label()
    check_text(name)
    assert len(name) <= 60 and "|" not in name
    hand_cases()
    generated()
    print("All manifest, boundary and batch checks passed.")
