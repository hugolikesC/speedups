"""Check the two implementations against a day-by-day timetable search."""

import application


def clock(text):
    assert len(text) == 4 and text.isdigit()
    hour, minute = divmod(int(text), 100)
    assert 0 <= hour < 24 and 0 <= minute < 60
    return 60 * hour + minute


def next_train(item):
    assert type(item) is str and 1 <= len(item) <= 96
    assert item.isascii() and item.isprintable()
    weekday, start, change, leave, mask = item.split(" ")
    assert weekday in ("1", "2", "3", "4", "5", "6", "7")
    assert len(mask) == 7 and "1" in mask and set(mask) <= {"0", "1"}
    arrival = clock(start)
    departure = clock(leave)
    minimum = int(change)
    assert 0 <= minimum <= 120
    # A late arrival can miss tomorrow's train and wait another full week.
    for offset in range(9):
        elapsed = offset * 1440 + departure - arrival
        if elapsed >= minimum and mask[(int(weekday) - 1 + offset) % 7] == "1":
            return elapsed
    raise AssertionError(item)


def compare(items, expected):
    result = application.fast(items)
    assert type(result) is tuple and result == expected
    assert all(type(x) is int and abs(x) < 2**62 for x in result)
    assert result == tuple(map(application.convert, items))


def check():
    title = application.label()
    assert type(title) is str and title.isascii() and title.isprintable()
    assert 1 <= len(title) <= 60 and "|" not in title
    hand = (
        ("1 0830 20 0850 1111100", 20),
        ("5 2350 25 0015 0000010", 25),
        ("5 2350 26 0015 0000010", 10105),
        ("7 2359 2 0000 1111111", 1441),
        ("7 2310 20 0040 1000000", 90),
        ("6 0930 30 1000 1111100", 2910),
        ("3 1145 60 1244 0010000", 10139),
        ("4 0000 0 0000 1111111", 0),
    )
    for item, value in hand:
        assert next_train(item) == application.convert(item) == value
        compare((item,), (value,))
        compare((item,) * 7, (value,) * 7)
    compare((), ())
    compare(tuple(x for x, _ in hand), tuple(v for _, v in hand))

    samples = []
    for seed in (1, 2):
        rows = application.unique(seed, 8192)
        assert type(rows) is tuple and len(rows) == len(set(rows)) == 8192
        assert rows == application.unique(seed, 8192)
        answers = tuple(map(next_train, rows))
        direct = tuple(map(application.convert, rows))
        assert direct == answers and all(type(v) is int for v in direct)
        compare(rows, answers)
        for n in (0, 1, 2, 19, 256):
            small = application.unique(seed, n)
            assert type(small) is tuple and small == rows[:n]
            compare(small, answers[:n])
        compare(rows[::-1], answers[::-1])
        samples.append(rows[:100])

    a, b = samples
    assert a != b
    mixed = a[1::2] + b[::-1] + a + b[::3] + a[:7]
    compare(mixed, tuple(map(next_train, mixed)))


if __name__ == "__main__":
    check()
