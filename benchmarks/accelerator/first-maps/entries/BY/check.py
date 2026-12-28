"""Check the cue sheet and its conversion without external data."""

from itertools import permutations

from application import convert, fast, label, unique


def verify(items):
    expected = tuple(map(convert, items))
    packets = fast(items)
    assert type(packets) is tuple and packets == expected
    for row, packet, single in zip(items, packets, expected):
        assert type(packet) is bytes and type(single) is bytes and len(packet) == 4
        r, g, b, w = packet
        assert min(r, g, b) == 0
        code = row.split()[2]
        level = int(code[6:], 16)
        for i, value in enumerate((r, g, b)):
            channel = int(code[2 * i:2 * i + 2], 16)
            whole, remainder = divmod(channel * level, 255)
            assert value + w == whole + (2 * remainder > 255)


def generated(seed):
    full = unique(seed, 8192)
    for n in (0, 1, 2, 7, 31, 32, 63, 64, 65, 257, 1023, 8191, 8192):
        rows = unique(seed, n)
        assert type(rows) is tuple and len(rows) == len(set(rows)) == n
        assert rows == unique(seed, n) == full[:n]
    for row in full:
        assert type(row) is str and 1 <= len(row) <= 96
        assert row.isascii() and row.isprintable()
        cue, lamp, code = row.split()
        assert len(cue) == 5 and cue[0] == 'C' and cue[1:].isdigit()
        assert len(lamp) == 3 and lamp[0] == 'F' and 1 <= int(lamp[1:]) <= 64
        assert len(code) == 8 and all(c in '0123456789ABCDEF' for c in code)
    verify(full)
    verify(full[::2] + full[1::2])
    return full


def main():
    title = label()
    assert type(title) is str and 1 <= len(title) <= 60
    assert title.isascii() and title.isprintable() and '|' not in title
    examples = (
        ('C0001 F01 FF0000FF', (255, 0, 0, 0)),
        ('C0002 F08 FFFFFFFF', (0, 0, 0, 255)),
        ('C0003 F12 80402080', (48, 16, 0, 16)),
        ('C0004 F34 00807F01', (0, 1, 0, 0)),
        ('C0005 F57 20408000', (0, 0, 0, 0)),
        ('C0006 F40 80402080', (48, 16, 0, 16)),
    )
    for row, channels in examples:
        assert convert(row) == bytes(channels)
        verify((row,))
    verify(())
    for order in permutations(tuple(row for row, _ in examples)):
        verify(order)
    a, b = generated(1), generated(2)
    assert a != b
    verify((a[0],) * 8192)
    verify(a[:1] + b[43:107] + a[:1])
    verify(a[:9] * 5 + b[100:700] + a[7::-1])
    verify(b[500::-3] + a[240:10:-2] + b[:6] * 50)
    verify(a[::2] + b[1::2][::-1])
    print('Cue generation and RGBW checks passed.')


if __name__ == '__main__':
    main()
