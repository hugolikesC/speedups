"""Independent field, ordering and batch checks for drawing sheet headings."""

import application


def check_batch(items):
    prepared = tuple(map(application.prepare, items))
    direct = tuple(map(application.finish, prepared))
    result = application.fast(items)
    assert type(result) is tuple and result == direct
    for raw, short, heading, actual in zip(items, prepared, direct, result):
        assert type(raw) is int and 0 <= raw <= 10**15
        sheet = str(raw)[:-5]
        assert 1 <= int(sheet) <= 99_999 and int(str(raw)[-5:]) > 0
        assert type(short) is bytes and short == sheet.encode("ascii")
        assert type(heading) is type(actual) is bytes
        assert actual == ("Sheet " + sheet.rjust(5, "0")).encode("ascii")
    return prepared


def hand():
    assert application.prepare(4_200_137) == b"42"
    assert application.finish(b"42") == b"Sheet 00042"
    records = (1_000_003, 900_025, 4_200_137, 100_001, 4_200_138, 9_999_999_999)
    wanted = (b"Sheet 00010", b"Sheet 00009", b"Sheet 00042",
              b"Sheet 00001", b"Sheet 00042", b"Sheet 99999")
    assert application.fast(records) == wanted
    assert application.fast(records * 2) == wanted * 2
    assert sorted(range(6), key=wanted.__getitem__) == [3, 1, 0, 2, 4, 5]
    check_batch(records)
    check_batch(())


def generated(seed):
    reference = application.make(seed, 8192, 8192)
    pool = tuple(map(application.prepare, reference))
    sizes = ((0, 0), (1, 1), (7, 4), (7, 7), (8, 3), (8, 8), (32, 1),
             (129, 17), (130, 17), (8192, 1), (8192, 127), (8192, 8192))
    for n, k in sizes:
        items = application.make(seed, n, k)
        assert type(items) is tuple and items == application.make(seed, n, k)
        assert len(items) == len(set(items)) == n
        prepared = check_batch(items)
        assert len(set(prepared)) == k
        assert prepared == tuple(pool[i % k] for i in range(n))
        check_batch(items[1::2] + items[::2][::-1])
    return reference


def main():
    label = application.label()
    assert type(label) is str and 1 <= len(label) <= 60
    assert label.isascii() and label.isprintable() and "|" not in label
    hand()
    a, b = generated(1), generated(2)
    assert a != b
    check_batch(a[:64] + b[31::-1] + a[7:22] + b[:1] * 50)
    check_batch((a[-1],) * 100)
    print("Drawing sheet checks passed.")


if __name__ == "__main__":
    main()
