"""Expand byte codes into complete records using transposed translation tables."""

from random import Random


def label():
    return (
        "Render indexed pixels with an RGB palette",
        "Write binary data as fixed octal escapes in a source literal",
        "Convert instrument readings to signed little-endian samples",
        "Serialize event counters as unsigned variable-length integers",
    )


def _encoder(kind, settings):
    if kind == "rgb":
        def color(code):
            return settings[code].to_bytes(3, "big")
        return color

    if kind == "octal":
        def escaped(code):
            return b"\\%03o" % code
        return escaped

    if kind == "sensor":
        zero, gain = settings

        def sample(code):
            return ((code - zero) * gain).to_bytes(2, "little", signed=True)
        return sample

    if kind == "varint":
        def varint(code):
            if code < 128:
                return bytes((code,))
            return bytes((code, 1))
        return varint

    raise ValueError("unknown conversion")


def direct(payload):
    kind, settings, data = payload
    return b"".join(map(_encoder(kind, settings), data))


def _gather(rows, data):
    return b"".join([rows[code] for code in data])


def strong(payload):
    kind, settings, data = payload
    if len(data) < 256:
        return direct(payload)
    rows = tuple(map(_encoder(kind, settings), range(256)))
    return _gather(rows, data)


def _expand(rows, data):
    width = len(rows[0])
    if any(len(row) != width for row in rows):
        return _gather(rows, data)

    # Column j maps an input code to byte j of its output record.
    packed = b"".join(rows)
    if width == 1:
        return data.translate(packed)
    result = bytearray(width * len(data))
    for j in range(width):
        result[j::width] = data.translate(packed[j::width])
    return bytes(result)


def optimized(payload):
    kind, settings, data = payload
    if len(data) < 256:
        return direct(payload)
    rows = tuple(map(_encoder(kind, settings), range(256)))
    return _expand(rows, data)


def cases(seed):
    rng = Random(seed)

    def pick(n):
        return int(rng.random() * n)

    palette = tuple(pick(1 << 24) for _ in range(256))
    pixels = bytes(pick(256) for _ in range(96 * (88 + pick(16))))
    binary = bytes(pick(256) for _ in range(12000 + pick(2048)))

    calibration = (96 + pick(64), 64 + pick(65))
    readings = bytearray()
    current = pick(256)
    for _ in range(6144 + pick(1024)):
        current = (current + pick(9) - 4) % 256
        readings.append(current)

    counts = bytes(pick(32) if pick(8) else 128 + pick(128)
                   for _ in range(4096 + pick(1024)))
    return {
        "first": ("rgb", palette, pixels),
        "second": ("octal", None, binary),
        "third": ("sensor", calibration, bytes(readings)),
        "adverse": ("varint", None, counts),
    }
