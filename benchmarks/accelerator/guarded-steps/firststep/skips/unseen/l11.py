"""Size a quoted Latin-1 string in UTF-8 JSON with the standard short escapes."""


def solve(data, seed):
    size = 2
    for x in data:
        if x < 32:
            if x == 8 or x == 9 or x == 10 or x == 12 or x == 13:
                size += 2
            else:
                size += 6
        elif x == 34 or x == 92 or x >= 128:
            size += 2
        else:
            size += 1
    return size


def control(data, seed):
    widths = bytearray(b"\x06" * 32 + b"\x01" * 96 + b"\x02" * 128)
    for short in b'\b\t\n\f\r"\\':
        widths[short] = 2
    return 2 + sum(data.translate(widths))
