"""Net processing credits for a fixed archive of incoming records.

Each insertion costs the base price plus one credit per earlier record
checked for duplicates. The account starts with 137 free credits. A small
price says nothing about the number of records in this archive.
"""


def archive_bill(price):
    total = -137
    for i in range(999_999_999_999_983):
        total += i + price
    return total


def witnesses():
    # The archive has odd length. Pair the first and last insertions,
    # then the second and next to last. Every pair costs twice the
    # middle insertion, which has exactly half the other records before it.
    count = 10**15 - 17
    middle = count // 2
    return [
        (archive_bill, (0,), {}, count * middle - 137),
        (archive_bill, (), {"price": 1}, count * (middle + 1) - 137),
        (archive_bill, (23,), {}, count * (middle + 23) - 137),
        (archive_bill, (), {"price": 384}, count * (middle + 384) - 137),
        (archive_bill, (385,), {}, count * (middle + 385) - 137),
        (archive_bill, (997,), {}, count * (middle + 997) - 137),
    ]
