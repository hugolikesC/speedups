"""Check physical band layouts, input construction and exact batch results."""

import application


def physical(code):
    """Enumerate both row counts using actual sticker edges and interior gaps."""
    width, height = divmod(code, 10_000)

    def capacity(length, size):
        count = 0
        while (count + 1) * size + count * 20 <= length:
            count += 1
        return count

    best = 0
    for across, depth in ((4100, 2870), (2870, 4100)):
        normal = capacity(across, width)
        turned = capacity(across, height)
        for i in range(capacity(depth, height) + 1):
            for j in range(capacity(depth, width) + 1):
                used = i * height + j * width + max(0, i + j - 1) * 20
                if used <= depth:
                    best = max(best, i * normal + j * turned)
    return best


def compare(items):
    expected = tuple(map(application.convert, items))
    result = application.fast(items)
    assert type(result) is tuple and result == expected
    for batch in (result, expected):
        assert all(type(value) is int and 0 <= value < 2**62 for value in batch)


def main():
    label = application.label()
    assert type(label) is str and 1 <= len(label) <= 60
    assert label.isascii() and label.isprintable() and "|" not in label
    manual = (
        (1000, 1000, 8),    # Four columns by two rows
        (1010, 558, 20),    # Exact fit on both axes with interior gaps
        (1011, 558, 17),    # One tenth of a millimetre wider
        (580, 980, 18),     # One tall row of six and three short rows of four
        (580, 880, 19),     # One wide column of four and five narrow columns of three
        (150, 150, 408),
        (1149, 1149, 6),
    )
    examples = []
    for width, height, expected in manual:
        for item in (width * 10_000 + height, height * 10_000 + width):
            assert physical(item) == application.convert(item) == expected
            examples.append(item)
    compare(tuple(examples))
    compare(())
    compare((examples[0],) * 257)

    samples = []
    for seed in (1, 2):
        for n in (0, 1, 3, 31, 129, 8192):
            items = application.unique(seed, n)
            assert type(items) is tuple and len(items) == len(set(items)) == n
            assert items == application.unique(seed, n)
            for item in items:
                assert type(item) is int and 0 <= item <= 10**12
                width, height = divmod(item, 10_000)
                assert 150 <= width <= 1149 and 150 <= height <= 1149
            compare(items)
        for item in items[::127]:
            assert application.convert(item) == physical(item)
        compare(items[1::2] + items[::2])
        samples.append(items)
    left, right = samples
    assert left != right
    mixed = left[:50] + right[12:90] + left[:50] + tuple(examples)
    compare(mixed[::-1])
    compare(tuple(examples))
    print("Passed physical layouts, distinct inputs and mixed batches.")


if __name__ == "__main__":
    main()
