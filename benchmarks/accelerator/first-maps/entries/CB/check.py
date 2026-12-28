"""Check generation and compare the two departure counters."""

import application


def by_minute(item):
    def minutes(clock):
        hour, minute = map(int, clock.split(":"))
        assert 0 <= hour < 30 and 0 <= minute < 60
        return 60 * hour + minute

    bands = []
    for text in item.split(" "):
        window, step = text.split("/")
        start, end = window.split("-")
        first, last, step = minutes(start), minutes(end), int(step)
        assert first <= last and step > 0
        bands.append((first, last, step))
    assert len(bands) == 2
    return sum(any(a <= t <= b and (t - a) % gap == 0 for a, b, gap in bands)
               for t in range(1 + max(b for _, b, _ in bands)))


def compare(items, expected=None):
    ordinary = tuple(map(application.convert, items))
    actual = application.fast(items)
    assert type(actual) is tuple and actual == ordinary
    assert all(type(x) is int and abs(x) < 2**62 for x in ordinary)
    assert all(type(x) is int for x in actual)
    if expected is not None:
        assert actual == expected


def generated(seed, n):
    items = application.unique(seed, n)
    assert type(items) is tuple and len(items) == len(set(items)) == n
    assert all(type(x) is str and 1 <= len(x) <= 96 and x.isascii() and x.isprintable()
               for x in items)
    assert items == application.unique(seed, n)
    return items


def main():
    title = application.label()
    assert type(title) is str and title.isascii() and title.isprintable()
    assert 1 <= len(title) <= 60 and "|" not in title
    hand = (
        "06:00-07:00/10 06:00-07:00/15",  # Seven plus five minus three shared times.
        "05:10-05:59/20 05:20-06:00/15",
        "23:30-25:00/30 23:45-24:45/15",
        "05:30-05:30/15 05:30-05:30/15",
        "00:00-00:00/15 24:00-24:00/15",
    )
    expected = (9, 5, 7, 1, 2)
    assert tuple(map(by_minute, hand)) == expected
    compare(hand, expected)
    compare(hand[:1] * 17, (9,) * 17)
    compare((), ())

    first, second = generated(1, 8192), generated(2, 8192)
    assert first != second and first[0] != second[0]
    for seed, all_items in ((1, first), (2, second)):
        compare(all_items)
        sample = all_items[::509] + all_items[-1:]
        compare(sample, tuple(map(by_minute, sample)))
        for n in (0, 1, 2, 37, 128, 257):
            items = generated(seed, n)
            compare(items[::-1])
            compare(items[1::2] + items[::2] + items[::3])
    mixed = first[::13] + second[::-11] + hand
    compare(mixed)
    compare(mixed[::-1] + mixed[::2] * 2)


if __name__ == "__main__":
    main()
