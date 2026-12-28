"""Check weekly waits by listing actual departures on a cyclic timeline."""

from bisect import bisect_left

import application as app


def minutes(text):
    hour, minute = map(int, text.split(b":"))
    assert 0 <= hour < 48 and 0 <= minute < 60
    return hour * 60 + minute


def listed(item, schedules):
    plan, stamp = item.rsplit(b" ", 1)
    if plan not in schedules:
        days, pattern = plan.split()
        bounds, interval = pattern.split(b"/")
        start, end = map(minutes, bounds.split(b"-"))
        gap = int(interval)
        assert 0 <= start < 1440 and 0 <= end - start < 1440 and gap > 0
        assert days and set(days) <= set(b"1234567")
        trips = []
        for digit in days.decode("ascii"):
            base = (int(digit) - 1) * 1440
            for departure in range(start, end + 1, gap):
                trips.append((base + departure) % 10080)
        trips.sort()
        trips.append(trips[0] + 10080)
        schedules[plan] = trips
    weekday, clock = stamp.split(b"@")
    assert 1 <= int(weekday) <= 7 and minutes(clock) < 1440
    now = (int(weekday) - 1) * 1440 + minutes(clock)
    times = schedules[plan]
    return times[bisect_left(times, now)] - now


def compare(items, expected=None):
    direct = tuple(map(app.convert, items))
    batch = app.fast(items)
    assert type(batch) is tuple and batch == direct
    for result in (direct, batch):
        assert all(type(wait) is int and 0 <= wait < 10080 for wait in result)
    if expected is not None:
        assert direct == expected
    return batch


def checked_inputs(seed):
    all_items = app.unique(seed, 8192)
    for n in (0, 1, 2, 4, 5, 31, 127, 255, 8191, 8192):
        items = app.unique(seed, n)
        assert type(items) is tuple and items == app.unique(seed, n)
        assert len(items) == len(set(items)) == n
        assert items == all_items[:n]
        assert all(type(item) is bytes and 1 <= len(item) <= 96 and
                   all(32 <= c <= 126 for c in item) for item in items)
        if n < 256:
            compare(items)
    schedules = {}
    answers = compare(all_items, tuple(listed(x, schedules) for x in all_items))
    assert len(schedules) == 128
    assert len({x.rsplit(b" ", 1)[1] for x in all_items}) == 64
    compare(all_items[::-1], answers[::-1])
    return all_items


def check():
    name = app.label()
    assert type(name) is str and 1 <= len(name) <= 60
    assert name.isascii() and name.isprintable() and "|" not in name
    examples = (
        (b"12345 06:00-22:00/15 1@06:00", 0),
        (b"12345 06:00-22:00/15 1@06:01", 14),
        (b"12345 06:00-22:00/15 5@22:01", 3359),
        (b"7 06:00-25:00/20 1@00:53", 7),
        (b"7 06:00-25:00/20 1@01:00", 0),
        (b"7 06:00-25:00/20 1@01:01", 8939),
        (b"67 06:00-24:55/20 7@00:41", 319),
        (b"67 06:00-24:55/20 7@00:39", 1),
        (b"1234567 05:00-25:00/10 5@04:59", 1),
    )
    records, waits = zip(*examples)
    compare((), ())
    compare(records, waits)
    compare(records[3:4] * 200, (7,) * 200)
    compare(records[:3] * 40, waits[:3] * 40)
    a, b = checked_inputs(1), checked_inputs(2)
    assert a != b
    combined = a[::7] + b[::-11] + a[::7] + records + b[:1] * 137
    shuffled = combined[1::2] + combined[::2]
    compare(shuffled)
    compare(tuple(reversed(shuffled)))
    compare(records, waits)
    print("Hand examples, two complete grids, permutations and mixed repeats passed.")


if __name__ == "__main__":
    check()
