"""Check the parser and optimized batch using a separate seven-day simulation."""

import application as app


def minute(text):
    hour, part = text.split(b":")
    assert len(hour) == len(part) == 2 and hour.isdigit() and part.isdigit()
    assert int(part) < 60
    return int(hour) * 60 + int(part)


def window(field):
    if field == b"-":
        return None
    start, end = map(minute, field.split(b"-"))
    assert 0 <= start < end <= 1440
    return start, end


def simulate(row):
    code, courts, size, regular, special, service, pause = row.split(b"|")
    assert len(code) == 11 and code[:1] == b"P" and code[1:].isdigit()
    step = int(size)
    assert step in (30, 45, 60, 90) and 1 <= int(courts) <= 12
    days = b"Mo Tu We Th Fr Sa Su".split()
    closed = window(pause)
    assert (service == b"-" and closed is None) or (service in days and closed)
    slots = 0
    for index, name in enumerate(days):
        hours = window(regular if index < 5 else special)
        if hours is None:
            continue
        cursor, closing = hours
        while cursor + step <= closing:
            if name == service and cursor < closed[1] and cursor + step > closed[0]:
                cursor = closed[1]
            else:
                slots += 1
                cursor += step
    return code + b"|" + str(slots * int(courts)).encode("ascii")


def compare(items, reference=None):
    direct = tuple(map(app.convert, items))
    actual = app.fast(items)
    assert type(actual) is tuple and actual == direct
    for outputs in direct, actual:
        assert all(type(x) is bytes and 1 <= len(x) <= 128 for x in outputs)
    if reference is not None:
        assert actual == reference


def main():
    label = app.label()
    assert type(label) is str and 1 <= len(label) <= 60
    assert label.isascii() and label.isprintable() and "|" not in label
    examples = (
        (b"P0000000001|4|60|08:00-18:00|09:00-16:00|We|12:30-13:30", b"P0000000001|248"),
        (b"P0000000002|2|45|08:00-10:00|-|Sa|09:00-11:00", b"P0000000002|20"),
        (b"P0000000002|2|45|08:00-10:00|-|Mo|07:00-09:00", b"P0000000002|18"),
        (b"P0000000002|2|45|08:00-10:00|-|Mo|07:00-11:00", b"P0000000002|16"),
        (b"P0000000003|1|60|08:00-10:00|09:00-12:00|Su|10:00-11:00", b"P0000000003|15"),
        (b"P0000000004|1|60|08:00-10:00|09:00-12:00|Fr|10:00-12:00", b"P0000000004|16"),
        (b"P0000000005|12|30|00:00-24:00|-|-|-", b"P0000000005|2880"),
        (b"P0000000006|1|90|-|17:10-18:40|Sa|18:40-19:00", b"P0000000006|2"),
        (b"P0000000007|3|45|06:00-07:30|-|Tu|06:45-07:00", b"P0000000007|27"),
    )
    records, answers = zip(*examples)
    assert tuple(map(simulate, records)) == answers
    compare(records, answers)
    compare(records * 5, answers * 5)
    compare((), ())
    large = []
    for seed in (1, 2):
        for n in (0, 1, 2, 3, 15, 16, 17, 127, 8192):
            rows = app.unique(seed, n)
            assert type(rows) is tuple and rows == app.unique(seed, n)
            assert len(rows) == len(set(rows)) == n
            assert len({x.split(b"|", 1)[0] for x in rows}) == n
            assert all(type(x) is bytes and 1 <= len(x) <= 96 and
                       all(32 <= byte <= 126 for byte in x) for x in rows)
            expected = tuple(map(simulate, rows))
            compare(rows, expected)
            compare(rows[::-1], expected[::-1])
        large.append(rows)
    a, b = large
    assert a != b
    mixed = a[2:512:3] + b[1:256:2]
    compare(mixed[::2] + mixed[1::2])
    compare(a[:1] * 128)
    compare((a[0], b[0], b[2]) * 70 + mixed)
    compare(mixed + a[:1] * 64 + mixed[::-1])
    compare(records)
    print("Passed 9 hand examples, both full 8192-row simulations and batch checks.")


if __name__ == "__main__":
    main()
