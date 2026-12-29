"""Check both conversions, the generator contract and the batch implementation."""

from math import gcd

from application import fast, finish, label, make, prepare


def printable(value):
    return (type(value) is str and 1 <= len(value) <= 120
            and value.isascii() and value.isprintable())


def check_reading(raw, field, text):
    # Decode the result and check its physical bounds in micrometres.
    assert printable(field) and field == str(raw // 10000)
    assert printable(text) and text.endswith(" in")
    metric, imperial = text[:-3].split(" cm / ")
    assert metric == field
    feet, inches = imperial.split(" ft ")
    parts = inches.split()
    fraction = 0
    if "/" in parts[-1]:
        numerator, denominator = map(int, parts.pop().split("/"))
        assert denominator in (2, 4, 8) and 0 < numerator < denominator
        assert gcd(numerator, denominator) == 1
        fraction = numerator * (8 // denominator)
    assert len(parts) <= 1
    whole = int(parts[0]) if parts else 0
    assert int(feet) >= 0 and 0 <= whole < 12
    shown = int(feet) * 304800 + whole * 25400 + fraction * 3175
    assert shown <= int(field) * 10000 < shown + 3175


def check_batch(items):
    expected = tuple(map(finish, map(prepare, items)))
    assert all(printable(value) for value in expected)
    actual = fast(items)
    assert type(actual) is tuple and actual == expected
    assert all(printable(value) for value in actual)
    return actual


def check_seed(seed):
    canonical = tuple(map(prepare, make(seed, 8192, 8192)))
    assert len(set(canonical)) == 8192
    for n, k in ((0, 0), (1, 1), (7, 3), (32, 1), (129, 17), (257, 256),
                 (8192, 127), (8192, 8192), (8192, 1)):
        items = make(seed, n, k)
        assert type(items) is tuple and items == make(seed, n, k)
        assert len(items) == n == len(set(items))
        assert all(type(x) is int and 0 <= x <= 10**15 for x in items)
        fields = tuple(map(prepare, items))
        assert len(set(fields)) == k
        assert fields == tuple(canonical[i % k] for i in range(n))
        replies = check_batch(items)
        for raw, field, text in zip(items, fields, replies):
            check_reading(raw, field, text)
        check_batch(items[::-1])
        check_batch(items[1::2] + items[::2])


def check():
    name = label()
    assert printable(name) and len(name) <= 60 and "|" not in name
    examples = (
        (0, "0", "0 cm / 0 ft 0 in"),
        (19999, "1", "1 cm / 0 ft 3/8 in"),
        (30000, "3", "3 cm / 0 ft 1 1/8 in"),
        (300000, "30", "30 cm / 0 ft 11 3/4 in"),
        (310000, "31", "31 cm / 1 ft 1/8 in"),
        (1009999, "100", "100 cm / 3 ft 3 1/4 in"),
        (1270000, "127", "127 cm / 4 ft 2 in"),
        (15240000, "1524", "1524 cm / 50 ft 0 in"),
    )
    for item, field, text in examples:
        assert prepare(item) == field and finish(field) == text
        assert fast((item,)) == (text,)
    check_batch(())
    # One full 25-foot cycle exercises every inch suffix.
    cycle = tuple(cm * 10000 for cm in range(762))
    rendered = check_batch(cycle)
    assert len({s.split(' ft ')[1] for s in rendered}) == 96
    for raw, text in zip(cycle, rendered):
        check_reading(raw, prepare(raw), text)
    check_seed(1)
    check_seed(2)
    first = make(1, 129, 17)
    second = make(2, 129, 17)
    assert first != second
    check_batch(first + second[::-1] + first[::3])
    check_batch((first[0], second[0], first[0]) * 400)
    values = (10**15, 10**15 - 1, 10**15 - 2, 0)
    for raw, text in zip(values, check_batch(values)):
        check_reading(raw, prepare(raw), text)


if __name__ == "__main__":
    check()
    print("OK - generator, exact label units, mixed batches and permutations")
