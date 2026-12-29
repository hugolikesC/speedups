"""Independent schedule arithmetic and differential checks for both paths."""

from datetime import timedelta

import application as app


def expected(label):
    day, face, period, zone, route = label.split(" ")
    days = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
    hour, minute = map(int, face.split(":"))
    if period == "AM" and hour == 12:
        hour = 0
    elif period == "PM" and hour < 12:
        hour += 12
    local = timedelta(days=days.index(day), hours=hour, minutes=minute)
    hours, minutes = map(int, zone[1:].split(":"))
    shift = timedelta(hours=hours, minutes=minutes)
    utc = local + shift if zone.startswith("-") else local - shift
    week_minute = (utc.days % 7) * 1440 + utc.seconds // 60
    venue, player, layer = map(int, route.split("."))
    return ((week_minute * 1000 + venue) * 100 + player) * 10 + layer


def compare(items, manual=None):
    direct = tuple(map(app.finish, map(app.prepare, items)))
    actual = app.fast(items)
    assert type(actual) is tuple and actual == direct
    for results in (direct, actual):
        assert all(type(x) is int and 0 <= x <= 10**15 for x in results)
    if manual is not None:
        assert direct == manual
    return actual


def worked():
    examples = (
        ("Mon 12:00 AM +00:00 001.01.0", 1010),
        ("Mon 12:15 AM +05:30 014.07.1", 9_765_014_071),
        ("Sun 11:45 PM -03:30 012.02.2", 195_012_022),
        ("Mon 12:00 PM +05:45 010.08.3", 375_010_083),
        ("Mon 12:15 AM +00:00 014.07.1", 15_014_071),
        ("Sun 07:00 PM -05:00 001.01.0", 1010),
        ("Sun 11:59 PM +00:00 999.99.9", 10_079_999_999),
        ("Mon 12:00 AM +00:00 000.00.0", 0),
    )
    records = tuple(f"{text}|B0000000001-{i:04d}".encode("ascii")
                    for i, (text, _) in enumerate(examples, 1))
    for raw, (text, key) in zip(records, examples):
        assert app.prepare(raw) == text
        assert app.finish(text) == expected(text) == key
    keys = compare(records, tuple(key for _, key in examples))
    assert sorted(range(len(keys)), key=keys.__getitem__) == [7, 0, 5, 4, 2, 3, 1, 6]
    compare(records[::-1] * 3, keys[::-1] * 3)


def boundary_days():
    # Distinct clocks and destinations, including minutes off the quarter hour.
    records = []
    zones = ("-03:30", "+05:45", "-08:00", "+00:00", "+09:30")
    for day in ("Sun", "Mon"):
        for minute in range(1440):
            hour, mm = divmod(minute, 60)
            face = 12 if hour in (0, 12) else hour if hour < 12 else hour - 12
            ampm = "AM" if hour < 12 else "PM"
            zone = zones[minute % len(zones)]
            line = len(records) + 1
            record = (f"{day} {face:02d}:{mm:02d} {ampm} {zone} "
                      f"{line // 10 + 1:03d}.01.{line % 10}|B0000000002-{line:04d}")
            records.append(record.encode("ascii"))
    items = tuple(records)
    compare(items, tuple(expected(r.decode("ascii").split("|")[0]) for r in items))


def recombined():
    # Reuse each address under several offsets, including opposite signs.
    labels = tuple(f"{stamp} {zone} {dest}"
                   for stamp in ("Mon 12:00 AM", "Fri 12:00 PM", "Sun 11:59 PM")
                   for zone in ("+00:00", "-03:30", "+03:30", "+05:45")
                   for dest in ("000.00.0", "016.08.1", "016.08.2", "999.99.9"))
    rows = tuple(f"{text}|B0000000002-{i:04d}".encode("ascii")
                 for i, text in enumerate(labels + labels[::-1], 1))
    keys = tuple(map(expected, labels))
    compare(rows, keys + keys[::-1])


def generated(seed):
    full = app.make(seed, 8192, 8192)
    pool = tuple(row.partition(b"|")[0].decode("ascii") for row in full)
    assert len(set(pool)) == 8192
    for n, k in ((0, 0), (1, 1), (32, 1), (7, 3), (129, 17), (263, 251),
                 (1025, 673), (8192, 127), (8192, 8192)):
        rows = app.make(seed, n, k)
        assert rows == app.make(seed, n, k)
        assert type(rows) is tuple and len(rows) == len(set(rows)) == n
        labels = tuple(map(app.prepare, rows))
        assert len(set(labels)) == k
        for i, (row, label) in enumerate(zip(rows, labels)):
            assert type(row) is bytes and 1 <= len(row) <= 120
            assert all(32 <= byte <= 126 for byte in row)
            assert type(label) is str and 1 <= len(label) <= 120
            assert label.isascii() and label.isprintable()
            assert label == pool[i % k] == row.decode("ascii").partition("|")[0]
        keys = compare(rows, tuple(map(expected, labels)))
        compare(rows[1::2] + rows[::2], keys[1::2] + keys[::2])
    return full


def main():
    name = app.label()
    assert type(name) is str and 1 <= len(name) <= 60
    assert name.isascii() and name.isprintable() and "|" not in name
    worked()
    boundary_days()
    recombined()
    a, b = generated(1), generated(2)
    assert app.prepare(a[0]) != app.prepare(b[0])
    mixed = a[::11] + b[::-7] + a[:12] * 3 + b[:1] * 20
    saved = compare(mixed)
    compare((), ())
    compare(mixed[::-1], saved[::-1])
    assert saved == tuple(map(app.finish, map(app.prepare, mixed)))
    print("All schedule checks passed.")


if __name__ == "__main__":
    main()
