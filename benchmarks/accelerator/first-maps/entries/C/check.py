"""Check the timetable, the individual glyph rule and all batch paths."""

import application


def render(line):
    return bytes(32 if c == 95 else c - 32 if 97 <= c <= 122 else c
                 for c in line)


def compare(items):
    expected = tuple(map(application.convert, items))
    answer = application.fast(items)
    assert type(answer) is tuple and answer == expected
    assert all(type(line) is bytes and len(line) <= 128 for line in answer)


def schedule(seed):
    rows = application.unique(seed, 8192)
    assert type(rows) is tuple and len(rows) == len(set(rows)) == 8192
    assert rows == application.unique(seed, 8192)
    departures = {}
    occupied = set()
    for row in rows:
        assert type(row) is bytes and 1 <= len(row) <= 96
        assert all(32 <= c <= 126 for c in row)
        time, route, to, _, _, via, _, _, bay, letter = row.split(b'_')
        assert (to, via, bay) == (b'to', b'via', b'bay')
        assert len(letter) == 1 and b'a' <= letter <= b'r'
        assert len(route) == 4 and route[:1] == b'r' and 1 <= int(route[1:]) <= 999
        h, m = map(int, time.split(b':'))
        assert 6 <= h <= 21 and 0 <= m < 60
        assert (time, letter) not in occupied
        occupied.add((time, letter))
        departures.setdefault(route, []).append(60 * h + m)
        value = application.convert(row)
        assert type(value) is bytes and value == render(row)
    assert len(departures) == 128
    for times in departures.values():
        assert len(times) == 64 and all(b - a == 15 for a, b in zip(times, times[1:]))
    for n in (0, 1, 2, 7, 8, 127, 128, 129, 255, 256, 257, 8192):
        part = application.unique(seed, n)
        assert type(part) is tuple and part == rows[:n] and len(part) == n
        compare(part)
    return rows


def main():
    label = application.label()
    assert type(label) is str and 1 <= len(label) <= 60 and '|' not in label
    assert label.isascii() and label.isprintable()
    a, b = schedule(1), schedule(2)
    assert a != b
    examples = (
        (a[0], b'06:00 R001 TO CEDAR PARK VIA CEDAR LANE BAY A'),
        (a[1], b'06:00 R002 TO MAPLE QUAY VIA OAK ROAD BAY B'),
        (b[0], b'06:01 R002 TO MAPLE PARK VIA MAPLE LANE BAY B'),
        (a[-1], b'21:59 R128 TO WILLOW GREEN VIA BIRCH WALK BAY B'),
    )
    for item, expected in examples:
        assert application.convert(item) == expected
        assert application.fast((item,)) == (expected,)
    compare(a[::-1])
    compare(tuple(a[(137 * i + 7) % 8192] for i in range(8192)))
    compare(a[::2] + b[1::2])
    compare((a[1], b[3], a[0], b[3], a[1]) * 777)
    compare(tuple(bytes(bytearray(a[7])) for _ in range(512)))
    # A periodic sample can misrepresent the rest in either direction.
    compare(tuple(a[0] if i % 8 == 0 else a[i] for i in range(256)))
    compare(tuple(b[i] if i % 8 == 0 else b[0] for i in range(256)))
    compare((a[0],) * 511 + (b[0],))
    glyphs = bytes(range(32, 127))
    assert application.fast((glyphs,) * 8) == (render(glyphs),) * 8
    print('OK  two complete timetables, hand examples, mixed and repeated batches')


if __name__ == '__main__':
    main()
