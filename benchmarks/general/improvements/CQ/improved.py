"""Collect changed records, convert them in one batch and replay the edits."""


def _triples(data, gray):
    # Transposing to byte planes gives two interleaved sets of 16-bit lanes.
    count = len(data) // 3
    a = int.from_bytes(data[::3], "little")
    b = int.from_bytes(data[1::3], "little")
    c = int.from_bytes(data[2::3], "little")
    unit = int.from_bytes(b"\1\0" * ((count + 1) // 2), "little")
    mask = unit * 255
    alternate = mask << 8
    if gray:
        x = 77 * (a & mask) + 150 * (b & mask) + 29 * (c & mask) + (unit << 7)
        y = (77 * (a & alternate) + 150 * (b & alternate)
             + 29 * (c & alternate) + (unit << 15))
        result = ((x >> 8) & mask) | ((y >> 8) & alternate)
    else:
        x = (unit << 9) + (c & mask) - (a & mask) - (b & mask)
        y = (unit << 17) + (c & alternate) - (a & alternate) - (b & alternate)
        result = (x & (255 * ((x >> 9) & unit))) | (
            y & (255 * ((y >> 9) & (unit << 8))))
    return result.to_bytes(count, "little")


def _minutes(data):
    # Packed minute-to-hour division, as in the packed-record baseline.
    n = len(data) // 2
    unit = int.from_bytes(b"\1\0" * n, "little")
    x = int.from_bytes(data, "little")
    hours = ((17 * x + ((x >> 4) & (unit * 127)) + unit * 7) >> 10) & (unit * 31)
    pairs = (x + 196 * hours).to_bytes(len(data), "little")
    high = pairs.translate(b"000000000011111111112222222222333333333344444444445555555555"
                           + b"\0" * 196)
    low = pairs.translate(b"0123456789" * 25 + b"012345")
    row = bytearray(b"00:00" * n)
    row[0::5], row[1::5] = high[1::2], low[1::2]
    row[3::5], row[4::5] = high[::2], low[::2]
    return bytes(row)


def _islands(delta, first, end, width):
    """Split a wide, sparsely changed span at long runs of unchanged bytes."""
    offset = first * width
    part = delta.to_bytes(end * width, "little")[offset:]
    gap = b"\0" * 64
    for piece in part.split(gap):
        stop = offset + len(piece)
        if piece:
            left = stop - len(piece.lstrip(b"\0"))
            right = offset + len(piece.rstrip(b"\0"))
            if left < right:
                yield left // width, (right - 1) // width + 1
        offset = stop + len(gap)


def _resize(old, new, width):
    """Number of complete records shared at either end, without overlap."""
    small, large = (old, new) if len(old) < len(new) else (new, old)
    limit = len(small)
    if large.startswith(small):
        return limit // width, 0
    if large.endswith(small):
        return 0, limit // width
    prefix = 0
    if small[0] == large[0]:
        left = int.from_bytes(small, "little") ^ int.from_bytes(large[:limit], "little")
        prefix = ((left & -left).bit_length() - 1) // (8 * width)
    if small[-1] != large[-1]:
        return prefix, 0
    rest = limit - prefix * width
    right = int.from_bytes(old[-rest:], "big") ^ int.from_bytes(new[-rest:], "big")
    suffix = ((right & -right).bit_length() - 1) // (8 * width) if right else rest // width
    return prefix, suffix


def _collect(pages, width, stride):
    """Return a stream of input bytes and an edit plan in output byte units."""
    # An integer replaces the full page, a triple replaces a single interval,
    # and a list changes several disjoint ranges without moving their offsets.
    edits = []
    parts = []
    old = b""
    previous = None
    bits = 8 * width
    for page in pages:
        if page == old:
            edits.append(None)
            continue
        n = len(page)
        if not old or not n or (n == len(old) and page[0] != old[0]
                               and page[n - width] != old[n - width]
                               and page[n // 2] != old[n // 2]):
            # A cheap dense guess. A false positive only adds conversions.
            parts.append(page)
            edits.append(n // width * stride)
            previous = None
        elif n != len(old):
            start, suffix = _resize(old, page, width)
            stop = n // width - suffix
            parts.append(page[start * width:stop * width])
            edits.append((start * stride, (len(old) // width - suffix) * stride,
                          (stop - start) * stride))
            previous = None
        else:
            current = int.from_bytes(page, "little")
            if previous is None:
                previous = int.from_bytes(old, "little")
            delta = previous ^ current
            previous = current
            first = ((delta & -delta).bit_length() - 1) // bits
            end = (delta.bit_length() - 1) // bits + 1
            span = end - first
            if span * width >= 128 and delta.bit_count() <= span:
                group = []
                for lo, hi in _islands(delta, first, end, width):
                    parts.append(page[lo * width:hi * width])
                    group.append((lo * stride, hi * stride))
                edits.append(group)
            elif span * width == n:
                parts.append(page)
                edits.append(span * stride)
            else:
                parts.append(page[first * width:end * width])
                edits.append((first * stride, end * stride, span * stride))
        old = page
    return b"".join(parts), edits


def _replay(converted, edits):
    answers = []
    result = b""
    buffer = None
    pos = 0
    for entry in edits:
        if type(entry) is int:
            result = converted[pos:pos + entry]
            pos += entry
            buffer = None
        elif entry is not None:
            if buffer is None:
                buffer = bytearray(result)
            if type(entry) is tuple:
                start, end, take = entry
                buffer[start:end] = converted[pos:pos + take]
                pos += take
            else:
                for start, end in entry:
                    take = end - start
                    buffer[start:end] = converted[pos:pos + take]
                    pos += take
            result = bytes(buffer)
        answers.append(result)
    return tuple(answers)


def improved(payload):
    kind, pages = payload
    if kind == "rgb" or kind == "stock":
        data, edits = _collect(pages, 3, 1)
        converted = _triples(data, kind == "rgb")
    elif kind == "time":
        data, edits = _collect(pages, 2, 5)
        converted = _minutes(data)
    else:
        raise ValueError("unknown operation")
    return _replay(converted, edits)
