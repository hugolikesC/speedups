"""Independent checks using fixed calendar dates and explicit UTC offsets."""

from datetime import datetime, timedelta

import application


def reference(line):
    start, origin, day, end, destination = line.split()
    departure = datetime.fromisoformat("2000-01-15T" + start + origin)
    arrival = datetime.fromisoformat("2000-01-15T" + end + destination)
    arrival += timedelta(days=int(day))
    return (arrival - departure) // timedelta(minutes=1)


def check_batch(items, expected=None):
    if expected is None:
        expected = tuple(map(reference, items))
    individual = tuple(map(application.convert, items))
    together = application.fast(items)
    assert type(together) is tuple
    assert all(type(x) is int and abs(x) < 2**62 for x in individual)
    assert all(type(x) is int and abs(x) < 2**62 for x in together)
    assert individual == expected == together


def main():
    name = application.label()
    assert type(name) is str and 1 <= len(name) <= 60
    assert name.isascii() and name.isprintable() and "|" not in name

    hand = (
        "08:20 +05:30 +0 09:10 +05:30",
        "23:40 +00:00 +1 01:05 +00:00",
        "10:15 +05:45 +0 11:00 +05:30",
        "22:00 +14:00 -1 23:30 -11:00",
        "23:30 -11:00 +2 02:00 +14:00",
        "06:55 -03:30 +0 10:40 +00:00",
        "06:15 -00:30 +0 07:00 +00:00",
        "23:15 -08:00 +1 12:00 -05:00",
    )
    check_batch(hand, (50, 85, 60, 150, 90, 15, 15, 585))
    check_batch(hand[::-1] + hand + hand[2:5])
    check_batch(())
    check_batch((hand[4],) * 23)

    large = []
    for seed in (1, 2):
        for n in (0, 1, 4, 5, 37, 256, 8192):
            items = application.unique(seed, n)
            assert type(items) is tuple and len(items) == len(set(items)) == n
            assert items == application.unique(seed, n)
            for item in items:
                assert type(item) is str and 1 <= len(item) <= 96
                assert item.isascii() and item.isprintable()
                assert len(item.split()[2]) == 2
            check_batch(items)
        large.append(items)

    first, second = large
    assert first != second
    check_batch(first[1::2] + first[::2])
    mixed = first[::71] + second[::-43]
    check_batch(mixed + mixed[::7] + hand + mixed[::-1])


if __name__ == "__main__":
    main()
