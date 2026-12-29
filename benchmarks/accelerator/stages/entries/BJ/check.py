"""Independent checks for the schedule, calendar labels and sort order."""

from datetime import datetime, timedelta

import application as app


def check_ascii(value, kind):
    assert type(value) is kind and 1 <= len(value) <= 120
    text = value if kind is str else value.decode("ascii")
    assert text.isascii() and text.isprintable()


def reference(row):
    placement, slot = row.split(" ")
    assert len(placement) == 14 and placement[0] == "P" and placement[1:].isdigit()
    date_code, clock, channel = slot.split("/")
    assert len(date_code) == 8 and len(clock) == 4 and len(channel) == 2
    assert date_code.isdigit() and clock.isdigit() and channel.isdigit()
    day, rest = divmod(int(date_code), 1000000)
    month, year = divmod(rest, 10000)
    hours, minutes = divmod(int(clock), 100)
    assert 6 <= hours < 30 and minutes < 60 and 1 <= int(channel) <= 99
    civil = datetime(year, month, day) + timedelta(minutes=hours * 60 + minutes)
    names = "Mon Tue Wed Thu Fri Sat Sun".split()
    date_text, time_text = civil.isoformat(timespec="minutes").split("T")
    text = f"{date_text} {names[civil.isoweekday() - 1]} {time_text}  Channel {channel}"
    return slot.encode("ascii"), text.encode("ascii"), (civil, int(channel))


def compare(rows, expected=None):
    direct = tuple(map(app.finish, map(app.prepare, rows)))
    batch = app.fast(rows)
    assert type(batch) is tuple and batch == direct
    if expected is not None:
        assert batch == expected
    assert all(type(x) is bytes for x in batch)
    assert all(type(x) is bytes for x in direct)
    return batch


def examples():
    slots = (
        "28022024/2505/03", "31122023/2359/11", "31122023/2400/11",
        "29022024/2907/98", "01012024/0600/02", "01012024/0600/12",
        "28022024/2505/03",
    )
    rows = tuple(f"P{i:013d} {slot}" for i, slot in enumerate(slots, 1))
    assert app.prepare(rows[0]) == b"28022024/2505/03"
    expected = (
        b"2024-02-29 Thu 01:05  Channel 03",
        b"2023-12-31 Sun 23:59  Channel 11",
        b"2024-01-01 Mon 00:00  Channel 11",
        b"2024-03-01 Fri 05:07  Channel 98",
        b"2024-01-01 Mon 06:00  Channel 02",
        b"2024-01-01 Mon 06:00  Channel 12",
        b"2024-02-29 Thu 01:05  Channel 03",
    )
    keys = compare(rows, expected)
    assert sorted(range(len(rows)), key=keys.__getitem__) == [1, 2, 4, 5, 0, 6, 3]
    compare(rows[::-1] + rows + rows[:3])
    compare((), ())


def boundaries():
    # Vary the minute and channel independently across midnight and centuries.
    slots = (f"{day}/{hour:02d}{minute:02d}/{channel:02d}"
             for day in ("28021900", "28022000", "29022000", "31122099", "28022100")
             for hour in (6, 23, 24, 29)
             for minute in (0, 1, 37, 59)
             for channel in (1, 99))
    rows = tuple(f"P{i:013d} {slot}" for i, slot in enumerate(slots, 1))
    expected = tuple(reference(row)[1] for row in rows)
    compare(rows, expected)
    compare(rows[::-1], expected[::-1])


def generated(seed):
    full = app.make(seed, 8192, 8192)
    pool = tuple(map(app.prepare, full))
    assert len(set(pool)) == 8192
    for n, k in ((0, 0), (1, 1), (2, 2), (9, 4), (32, 1), (129, 17),
                 (257, 128), (8192, 127), (8192, 8192)):
        rows = app.make(seed, n, k)
        assert type(rows) is tuple and rows == app.make(seed, n, k)
        assert len(rows) == len(set(rows)) == n
        assert len({row[:14] for row in rows}) == n
        codes = tuple(map(app.prepare, rows))
        assert len(set(codes)) == k
        if n:
            assert codes == tuple(pool[i % k] for i in range(n))
        keys = compare(rows)
        chronological = []
        for row, code, key in zip(rows, codes, keys):
            check_ascii(row, str)
            check_ascii(code, bytes)
            check_ascii(key, bytes)
            expected_code, expected_key, order = reference(row)
            assert code == expected_code and key == expected_key
            chronological.append(order)
        assert sorted(range(n), key=keys.__getitem__) == sorted(
            range(n), key=chronological.__getitem__)
        compare(rows[1::2] + rows[::2][::-1])
    return full


def main():
    title = app.label()
    check_ascii(title, str)
    assert len(title) <= 60 and "|" not in title
    examples()
    boundaries()
    left, right = generated(1), generated(2)
    assert left != right and app.prepare(left[0]) != app.prepare(right[0])
    mixed = tuple(x for pair in zip(left[:257], right[-257:]) for x in pair)
    compare(mixed + mixed[::-1] + mixed[::7])
    compare((mixed[0],) * 17)
    print("Calendar, sort order, generation and batch checks passed")


if __name__ == "__main__":
    main()
