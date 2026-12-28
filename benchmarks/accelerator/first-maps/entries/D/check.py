"""Verify packing, generation, ordering and minimal space requirements."""

from application import convert, fast, label, unique


def verify(items):
    reference = tuple(map(convert, items))
    actual = fast(items)
    assert type(actual) is tuple and actual == reference
    assert all(type(value) is int for value in actual)
    for item, answer in zip(items, reference):
        assert type(answer) is int and 0 <= answer < 2**62
        # Check the minimum feasible number of spaces by reading decimal fields.
        digits = str(item).zfill(7)
        quantity = int(digits[:-6])
        units = 1 + int(digits[-6:-4])
        width = 1 + int(digits[-4:-2])
        height = 1 + int(digits[-2:])
        capacity = units * width * height
        assert (answer - 1) * capacity < quantity <= answer * capacity


def generated(seed):
    whole = unique(seed, 8192)
    for n in (0, 1, 2, 7, 31, 32, 33, 127, 257, 8191, 8192):
        items = unique(seed, n)
        assert type(items) is tuple and len(items) == len(set(items)) == n
        assert all(type(item) is int and 0 <= item <= 10**12 for item in items)
        assert items == unique(seed, n) == whole[:n]
        verify(items)
    return whole


def check():
    name = label()
    assert type(name) is str and 1 <= len(name) <= 60
    assert name.isascii() and name.isprintable() and "|" not in name

    # Packing code 110703 means 12 units, 8 cartons per layer, 4 layers.
    examples = ((0, 0), (110_703, 0), (1_110_703, 1), (383_110_703, 1),
                (384_110_703, 1), (385_110_703, 2), (768_110_703, 2),
                (120_050_402, 2), (999_999_999_999, 1), (10**12, 1_000_000))
    for item, expected in examples:
        assert convert(item) == expected
        assert fast((item,)) == (expected,)
    verify(tuple(item for item, _ in examples))
    verify(())

    first = generated(1)
    second = generated(2)
    assert first[:2] == (138_000_302, 7_021_030_904)
    assert second[0] == 276_000_302
    assert first != second
    verify(first[::-1])
    verify(second[1::2] + second[::2])
    verify(first[:64] + second[:96] + first[:64])
    verify((385_110_703,) * 8192)
    verify((first[0], second[0], first[0], 0) * 256)
    # Both directions of a misleading prefix must preserve order and values.
    verify(first[:4] * 8 + second[:512])
    verify(first[:32] + second[:3] * 200)
    # Check the boundary where the optional full-record index switches.
    for distinct in (24, 25):
        verify(first[:distinct] + first[:32 - distinct] + second[:32])


if __name__ == "__main__":
    check()
    print("OK - generation, hand examples, minimal capacities and ordered batches")
