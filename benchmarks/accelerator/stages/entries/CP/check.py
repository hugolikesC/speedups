"""Check page identity, the fold layout and exact ordered batch results."""

import application


def printable(value, limit=120):
    assert type(value) is str and 1 <= len(value) <= limit
    assert value.isascii() and value.isprintable()


def reference(item):
    """Find the panel by enumerating both faces from the outer sheet inward."""
    digits = str(item).zfill(15)
    job = digits[:7]
    page = int(digits[7:10])
    section = (page + 15) // 16
    low = 16 * section - 15
    high = 16 * section
    for sheet in range(1, 5):
        for side, left, right in (("front", high, low), ("back", low + 1, high - 1)):
            if page == left or page == right:
                hand = "left" if page == left else "right"
                return f"Job {job}, section {section}, sheet {sheet}, {side} {hand}"
        low += 2
        high -= 2
    raise AssertionError("page outside section")


def check_batch(items):
    direct = tuple(map(application.finish, map(application.prepare, items)))
    actual = application.fast(items)
    assert type(actual) is tuple and len(actual) == len(items)
    assert actual == direct
    for raw, expected, result in zip(items, direct, actual):
        printable(expected)
        printable(result)
        assert result == reference(raw)


def check_samples():
    cases = (
        (100_100_000, "0000001001", "Job 0000001, section 1, sheet 1, front right"),
        (4_201_800_007, "0000042018", "Job 0000042, section 2, sheet 1, back left"),
        (4_200_800_129, "0000042008", "Job 0000042, section 1, sheet 4, back left"),
        (4_200_900_129, "0000042009", "Job 0000042, section 1, sheet 4, back right"),
        (4_201_699_999, "0000042016", "Job 0000042, section 1, sheet 1, front left"),
        (999_999_999_299_999, "9999999992", "Job 9999999, section 62, sheet 1, front left"),
    )
    for item, code, text in cases:
        assert application.prepare(item) == code
        assert application.finish(code) == text
        assert application.fast((item,)) == (text,)
    check_batch(tuple(raw for raw, _, _ in cases))
    # Complete sections outside the generated range of publication sizes.
    check_batch(tuple(42 * 10**8 + page * 10**5 + 9 for page in range(1, 993)))


def check_seed(seed):
    canonical = tuple(map(application.prepare, application.make(seed, 8192, 8192)))
    for n, k in ((0, 0), (1, 1), (32, 1), (17, 16), (129, 17),
                 (251, 129), (8192, 1), (8192, 127), (8192, 8192)):
        items = application.make(seed, n, k)
        assert type(items) is tuple and len(items) == n
        assert items == application.make(seed, n, k)
        assert all(type(x) is int and 0 <= x <= 10**15 for x in items)
        assert len(set(items)) == n
        prepared = tuple(map(application.prepare, items))
        assert len(set(prepared)) == k
        for i, key in enumerate(prepared):
            printable(key)
            assert key == str(items[i]).zfill(15)[:10] == canonical[i % k]
        check_batch(items)
        check_batch(items[1::2][::-1] + items[::2])
    return canonical


def main():
    name = application.label()
    printable(name, 60)
    assert "|" not in name
    check_samples()
    first = check_seed(1)
    second = check_seed(2)
    assert first[0] != second[0]
    a = application.make(1, 1008, 97)
    b = application.make(2, 1008, 83)
    mixed = tuple(x for pair in zip(a, b[::-1]) for x in pair)
    check_batch(mixed)
    check_batch(mixed[::-1] + (a[0], b[1], a[0]) * 120 + mixed)
    check_batch((b[-1],) * 8192)
    check_batch(())


if __name__ == "__main__":
    main()
