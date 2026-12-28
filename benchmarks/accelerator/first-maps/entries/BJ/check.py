"""Check weekly bookings by placing complete sessions on a minute scale."""

from application import convert, fast, label, unique


def minute(text):
    assert len(text) == 5 and text[2] == ":"
    hour, part = divmod(int(text.replace(":", "")), 100)
    assert 0 <= hour < 24 and part in (0, 15, 30, 45)
    return 60 * hour + part


def reference(row):
    code, mask, size, am, pm = row.split()
    assert code.startswith("C") and code[1:].isdigit()
    assert len(mask) == 7 and "-" * 7 != mask
    assert all(mark in ("-", day) for mark, day in zip(mask, "MTWTFSS"))
    step = int(size)
    assert step in (30, 45, 60, 90)
    sessions = 0
    last_close = -1
    for text in (am, pm):
        start, stop = map(minute, text.split("-"))
        assert last_close < start < stop
        last_close = stop
        while start + step <= stop:
            start += step
            sessions += 1
    return sum(sessions for mark in mask if mark != "-")


def verify(items, expected=None):
    if expected is None:
        expected = tuple(map(reference, items))
    direct = tuple(map(convert, items))
    assert all(type(x) is int and abs(x) < 2**62 for x in direct)
    assert direct == expected
    actual = fast(items)
    assert type(actual) is tuple and all(type(x) is int for x in actual)
    assert actual == expected


def check():
    title = label()
    assert type(title) is str and 1 <= len(title) <= 60
    assert title.isascii() and title.isprintable() and "|" not in title

    examples = (
        "C000018 MTWTF-- 45 08:00-11:30 13:15-18:45",
        "C000093 -----SS 90 09:30-11:00 14:00-16:30",
        "C115622 MTWTFSS 30 06:30-12:30 13:00-21:00",
        "C000018 -TWTFSS 60 08:00-11:30 13:15-18:45",
        "C000020 MTWTFS- 45 08:45-12:00 13:45-18:00",
    )
    # The first court fits four morning and seven afternoon sessions per day.
    verify(examples, (55, 4, 196, 48, 54))
    verify(())
    verify(examples[:1] * 71, (55,) * 71)
    verify(examples + examples[::-1] + examples[::2])

    for seed in (1, 2):
        for n in (0, 1, 2, 17, 257, 8192):
            rows = unique(seed, n)
            assert type(rows) is tuple and len(rows) == len(set(rows)) == n
            assert rows == unique(seed, n)
            assert all(type(row) is str and row.isascii() and row.isprintable()
                       and 1 <= len(row) <= 96 for row in rows)
            verify(rows)
        verify(rows[1::2] + rows[::2][::-1])

    a, b = unique(1, 300), unique(2, 300)
    assert a != b
    mixed = tuple(value for pair in zip(a, b[::-1]) for value in pair)
    verify(mixed[::4] + mixed + mixed[::-1] + mixed[:1])
    verify(mixed[:1] + mixed[1:9] + mixed[:1])
    print("Schedule generation and weekly capacity checks passed")


if __name__ == "__main__":
    check()
