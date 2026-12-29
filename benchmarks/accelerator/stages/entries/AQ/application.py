"""Convert compact RGBA swatches to opaque palette previews on white."""

_DIGITS = b"0123456789ABCDEF"


def label():
    return "Opaque previews for transparent palette swatches"


def make(seed, n, k):
    if not n:
        return ()
    first_slot = seed >> 16
    palette = []
    for j in range(k):
        rgba = (seed * 0x3A71 + j * 0x259D) % 65536
        token = b"%04X" % rgba
        palette.append(int.from_bytes(token, "big") << 16)
    return tuple(palette[i % k] | (first_slot + i) for i in range(n))


def prepare(item):
    """Extract the four stored ASCII hex digits above the slot number."""
    return (item >> 16).to_bytes(4, "big")


def finish(value):
    """Blend the four-bit channels over white and emit a six-digit RGB code."""
    rgba = int(value, 16)
    red = rgba >> 12
    green = (rgba >> 8) & 15
    blue = (rgba >> 4) & 15
    alpha = rgba & 15
    scale = 17 * alpha
    white = 255 * (15 - alpha) + 7
    return b"#%02X%02X%02X" % (
        (white + scale * red) // 15,
        (white + scale * green) // 15,
        (white + scale * blue) // 15,
    )


def _ramp(symbol):
    """Index formatted channel values by their original ASCII byte."""
    alpha = _DIGITS.index(symbol)
    row = [None] * 128
    for level, digit in enumerate(_DIGITS):
        distance = (15 - level) * 17 * alpha
        row[digit] = b"%02X" % (255 - (distance + 7) // 15)
    return row


def fast(items):
    previews = {}
    ramps = {}
    result = []
    for item in items:
        key = item >> 16
        rgb = previews.get(key)
        if rgb is None:
            token = key.to_bytes(4, "big")
            red, green, blue, alpha = token
            row = ramps.get(alpha)
            if row is None and alpha not in ramps:
                # Defer table construction until another color needs this alpha.
                ramps[alpha] = None
                rgb = finish(token)
            else:
                if row is None:
                    ramps[alpha] = row = _ramp(alpha)
                rgb = b"#" + row[red] + row[green] + row[blue]
            previews[key] = rgb
        result.append(rgb)
    return tuple(result)
