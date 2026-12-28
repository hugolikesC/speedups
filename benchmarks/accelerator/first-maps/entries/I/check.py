"""Check ferry waits against an explicit walk through the service dates."""
import application


def enumerate_wait(item):
    assert type(item) is bytes and len(item) == 24
    assert all(32 <= byte <= 126 for byte in item)
    weekday, inbound, margin, outbound, mask = item.decode("ascii").split(" ")
    assert weekday in "1234567" and len(weekday) == 1
    assert len(mask) == 7 and set(mask) <= {"0", "1"} and "1" in mask
    assert len(margin) == 2 and margin.isdecimal()

    def minutes(clock):
        h, m = clock.split(":")
        assert len(h) == len(m) == 2 and h.isdecimal() and m.isdecimal()
        assert int(h) < 24 and int(m) < 60
        return 60 * int(h) + int(m)

    arrive, leave = minutes(inbound), minutes(outbound)
    for offset in range(9):
        if mask[(int(weekday) - 1 + offset) % 7] == "1":
            elapsed = 1440 * offset + leave - arrive
            if elapsed >= int(margin):
                return elapsed
    raise AssertionError("No catchable service")


def compare(rows, expected=None):
    simple = tuple(map(application.convert, rows))
    batch = application.fast(rows)
    assert type(batch) is tuple
    for answers in (simple, batch):
        assert all(type(value) is int and 0 <= value <= 10178 for value in answers)
    assert batch == simple == tuple(map(enumerate_wait, rows))
    if expected is not None:
        assert batch == expected


def hand():
    rows = (b"1 09:05 15 09:20 1111100", b"3 12:00 00 12:00 0010000",
            b"5 23:50 10 00:15 1111100", b"7 23:58 15 00:10 1000000",
            b"6 23:30 45 00:15 0000001", b"1 09:30 99 11:08 1000000")
    # Friday at 23:50 to Monday at 00:15 spans two full days and 25 minutes.
    compare(rows, (15, 0, 2905, 10092, 45, 10178))
    compare(rows[:1] * 79, (15,) * 79)
    compare((), ())


def calendars():
    for clocks in ("09:00 30 09:30", "16:00 20 15:00", "23:59 05 00:03"):
        rows = tuple(f"{day} {clocks} {mask:07b}".encode("ascii")
                     for mask in range(1, 128) for day in range(1, 8))
        compare(rows)


def main():
    name = application.label()
    assert type(name) is str and 1 <= len(name) <= 60 and "|" not in name
    assert name.isascii() and name.isprintable()
    hand()
    calendars()
    samples = []
    for seed in (1, 2):
        for n in (0, 1, 2, 17, 511, 8192):
            rows = application.unique(seed, n)
            assert type(rows) is tuple and len(rows) == len(set(rows)) == n
            assert rows == application.unique(seed, n)
            compare(rows)
        samples.append(rows[:317])
    a, b = samples
    assert a != b
    compare(a[1::2] + a[::2])
    compare(b[::-1] + a)
    compare((a[:13] + b[:21]) * 7)
    compare(a[:1] + b[:1] * 13 + a[1:2])
    compare(a[:1] + b[:1] * 10 + a[1:2] + b[:1] * 10 + a[2:3])


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions for this check")
    main()
