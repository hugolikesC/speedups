"""Shape-specific byte expansion. All table construction is local to the job."""

from struct import Struct


def _rgb(palette, data):
    if len(data) < 16:
        return b"".join(palette[x].to_bytes(3, "big") for x in data)
    # One native pack into 00 RR GG BB words. Ignore each leading zero.
    words = Struct(">256I").pack(*palette)
    result = bytearray(3 * len(data))
    result[0::3] = data.translate(words[1::4])
    result[1::3] = data.translate(words[2::4])
    result[2::3] = data.translate(words[3::4])
    return bytes(result)


def _octal(data):
    if len(data) < 16:
        return b"".join(b"\\%03o" % x for x in data)
    # The three digits change once per 64, 8 and 1 codes respectively.
    digits = b"01234567"
    high = b"".join(bytes((d,)) * 64 for d in digits[:4])
    middle = b"".join(bytes((d,)) * 8 for d in digits) * 4
    result = bytearray(b"\\000") * len(data)
    result[1::4] = data.translate(high)
    result[2::4] = data.translate(middle)
    result[3::4] = data.translate(digits * 32)
    return bytes(result)


def _sensor(settings, data):
    zero, gain = settings
    if len(data) < 16:
        return Struct("<%dh" % len(data)).pack(*((x - zero) * gain for x in data))
    first = -zero * gain
    words = Struct("<256h").pack(*range(first, first + 256 * gain, gain))
    result = bytearray(2 * len(data))
    result[::2] = data.translate(words[::2])
    result[1::2] = data.translate(words[1::2])
    return bytes(result)


def _varint(data):
    if data.isascii():
        return data
    # Probe endpoints of both length classes. A missing byte other than
    # 1 cannot appear in the answer and can safely mark an unused position.
    for pad in (b"\x00", b"\x7f", b"\x80", b"\xff"):
        if pad not in data:
            pairs = bytearray(2 * len(data))
            pairs[::2] = data
            pairs[1::2] = data.translate(pad * 128 + bytes((1,)) * 128)
            return bytes(pairs.translate(None, pad))

    # No spare symbol required. Encode low bytes as (x,2,0) and high
    # bytes as (x,1,0). Neither marker can start at a payload byte.
    triples = bytearray(3 * len(data))
    triples[::3] = data
    triples[1::3] = data.translate(bytes((2,)) * 128 + bytes((1,)) * 128)
    # Removing the high marker first leaves only 0 or 1 at record ends.
    # Thus (2,0) still cannot occur across a record boundary.
    return bytes(triples.replace(b"\x01\x00", b"\x01").replace(b"\x02\x00", b""))


def competitor(payload):
    kind, settings, data = payload
    if kind == "rgb":
        return _rgb(settings, data)
    if kind == "octal":
        return _octal(data)
    if kind == "sensor":
        return _sensor(settings, data)
    if kind == "varint":
        return _varint(data)
    raise ValueError(kind)
