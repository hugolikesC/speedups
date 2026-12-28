"""Expand a byte stream by columns, factoring exact repetitions when possible."""

from struct import Struct


def _repeat_unit(data):
    # Restrict the search to periods at most one byte alphabet long.
    # Count nonoverlapping occurrences so that equality proves full coverage.
    size = len(data)
    if size >= 512:
        step = data.find(data[:256], 1, 512)
        if step > 0:
            unit = data[:step]
            # Leave the last (possibly partial or edited) record unchecked.
            copies = (size - 1) // step
            end = step * copies
            if data.count(unit, 0, end) == copies:
                tail = data[end:]
                if tail == unit:
                    return unit, copies + 1, b""
                if copies > 1:
                    return unit, copies, tail
    return data, 1, b""


def _fixed(data, columns, fill=None):
    # Mutable source gives mutable translations for extended slice assignment.
    source = bytearray(data)
    width = len(columns)
    if fill is None:
        result = bytearray(width * len(data))
    else:
        result = bytearray(fill) * len(data)
    for j, table in enumerate(columns):
        if table is not None:
            result[j::width] = source.translate(table)
    del source
    return bytes(result)


def _rgb(palette, data):
    if len(data) < 16:
        return b"".join(palette[x].to_bytes(3, "big") for x in data)
    words = Struct(">256I").pack(*palette)
    red, green, blue = words[1::4], words[2::4], words[3::4]
    if red == green == blue:
        shade = bytearray(data).translate(red)
        out = bytearray(3 * len(data))
        out[::3] = out[1::3] = out[2::3] = shade
        del shade
        return bytes(out)
    return _fixed(data, (red, green, blue))


def _octal(data):
    if len(data) < 16:
        return b"".join(b"\\%03o" % x for x in data)
    digits = b"01234567"
    high = b"".join(digits[j:j + 1] * 64 for j in range(4))
    middle = b"".join(digits[j:j + 1] * 8 for j in range(8)) * 4
    return _fixed(data, (None, high, middle, digits * 32), b"\\000")


def _sensor(settings, data):
    zero, gain = settings
    if len(data) < 16:
        return Struct("<%dh" % len(data)).pack(*((x - zero) * gain for x in data))
    first = -zero * gain
    packed = Struct("<256h").pack(*range(first, first + 256 * gain, gain))
    return _fixed(data, (packed[::2], packed[1::2]))


def _varint(data):
    # The low code 127 can be reserved even when the full alphabet occurs.
    # Its escape (255, 0) is impossible in a valid unsigned byte encoding.
    pad = b"\x7f"
    source = bytearray(data)
    pairs = bytearray(2 * len(data))
    escape = pad in source
    if escape and 0 not in source:
        pad = b"\x00"
        escape = False
    if escape:
        pairs[::2] = source.replace(pad, b"\xff")
        tags = pad * 127 + b"\x00" + b"\x01" * 128
    else:
        pairs[::2] = source
        tags = pad * 128 + b"\x01" * 128
    pairs[1::2] = source.translate(tags)
    del source
    compact = pairs.translate(None, pad)
    del pairs
    if escape:
        compact = compact.replace(b"\xff\x00", pad)
    return bytes(compact)


def _convert(kind, settings, data):
    if kind == "rgb":
        return _rgb(settings, data)
    if kind == "octal":
        return _octal(data)
    if kind == "sensor":
        return _sensor(settings, data)
    if kind == "varint":
        return _varint(data)
    raise ValueError(kind)


def improved(payload):
    kind, settings, data = payload
    if kind == "varint" and data.isascii():
        return bytes(data)
    unit, copies, tail = _repeat_unit(data)
    record = _convert(kind, settings, unit)
    if not tail:
        return record * copies

    # One final join, sharing one enlarged record across at most 64 slots.
    # This bounds the list even if the repeated unit was a single byte.
    last = _convert(kind, settings, tail)
    group = (copies + 63) // 64
    groups, spare = divmod(copies, group)
    return b"".join([record * group] * groups + [record * spare, last])
