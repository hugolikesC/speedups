"""Per-call shift sharing with signed differences in wide integer lanes."""

from bisect import insort


def _assign(row):
    available = []
    answer = [0] * (len(row) // 2)
    for p in sorted(range(0, len(row), 2), key=row.__getitem__):
        if available and available[0][0] <= row[p]:
            room = available.pop(0)[1]
        else:
            room = len(available)
        insort(available, (row[p + 1], room))
        answer[p // 2] = room
    return tuple(answer)


def _contrast(pixels, ones):
    # With bias, even the most negative residual fits in a positive lane.
    sides = (pixels << 16) + (pixels >> 16)
    ends = (pixels << 128) + (pixels >> 128)
    biased = (pixels << 2) + 2016 * ones - sides - ends
    selected = ((biased >> 11) & ones) * 255
    b = selected.to_bytes(128, "little")
    return (b[18:30:2] + b[34:46:2] + b[50:62:2] +
            b[66:78:2] + b[82:94:2] + b[98:110:2])


def _route(row):
    a, b, c, d, e, f = row[:6]
    b += a
    c += b
    d += c
    e += d
    f += e
    for i in (6, 12, 18, 24, 30):
        a += row[i]
        b = row[i + 1] + (a if a < b else b)
        c = row[i + 2] + (b if b < c else c)
        d = row[i + 3] + (c if c < d else d)
        e = row[i + 4] + (d if d < e else e)
        f = row[i + 5] + (e if e < f else f)
    return f


def competitor(payload):
    kind, rows = payload
    toll = kind == "toll"
    image = kind == "stencil"
    exact = {}
    answers = []
    width = -1
    convert = int.from_bytes
    for row in rows:
        value = exact.get(row)
        if value is None:
            if not row:
                answers.append(())
                continue
            if len(row) != width:
                # Schedule sizes may differ. Reuse only within a single width.
                width = len(row)
                wide = bytearray(2 * width)
                ones = convert(b"\x01\x00" * width, "little")
                shapes = {}
            wide[::2] = row
            packed = convert(wide, "little")
            anchor = row[0]
            # Signed digits in [-255,255] are unique in radix 65536.
            key = packed - anchor * ones
            value = shapes.get(key)
            if value is None:
                if toll:
                    value = _route(row) - 11 * anchor
                elif image:
                    value = _contrast(packed, ones)
                else:
                    value = _assign(row)
                shapes[key] = value
            if toll:
                value += 11 * anchor
            exact[row] = value
        answers.append(value)
    return tuple(answers)
