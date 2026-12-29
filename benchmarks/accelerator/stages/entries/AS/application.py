"""Label vector fills by their displayed hex color and nearest palette name."""

from binascii import unhexlify


# The two rows of the editor's palette, in red-green-blue bit order.
_FULL = (b"Black", b"Blue", b"Green", b"Cyan", b"Red", b"Magenta", b"Yellow", b"White")
_MUTED = (b"Charcoal", b"Muted blue", b"Muted green", b"Muted cyan",
          b"Muted red", b"Muted magenta", b"Muted yellow", b"Silver")


def label():
    return "Palette labels for translucent vector fills"


def make(seed, n, k):
    papers = (0xFFFFFF, 0x20242C, 0xF4EBDB, 0xD4E8F4)
    rows = []
    for i in range(n):
        swatch = i % k
        # An odd color step visits every 24-bit RGB value before repeating.
        rgb = (seed * 0x3973B5 + swatch * 0xA9433D) % (1 << 24)
        alpha = 255 - 3 * (((seed - 1) // (1 << 24) + 11 * swatch) % 64)
        paper = papers[(seed + swatch // 4) % 4]
        rows.append(b"path-%04d #%06X%02X #%06X" % (i + 1, rgb, alpha, paper))
    return tuple(rows)


def prepare(item):
    # The fixed suffix is the fill #RRGGBBAA and canvas #RRGGBB.
    return item[-17:]


def _composite(value):
    r, g, b, alpha = unhexlify(value[1:9])
    if alpha == 255:
        return r, g, b
    x, y, z = unhexlify(value[11:])
    rest = 255 - alpha
    return ((r * alpha + x * rest + 127) // 255,
            (g * alpha + y * rest + 127) // 255,
            (b * alpha + z * rest + 127) // 255)


def finish(value):
    r, g, b = _composite(value)
    # Both rows switch to the higher level of each channel at 128.
    column = 4 * (r >= 128) + 2 * (g >= 128) + (b >= 128)
    x, y, z = min(r, 255 - r), min(g, 255 - g), min(b, 255 - b)
    full = x * x + y * y + z * z
    muted = (x - 64) ** 2 + (y - 64) ** 2 + (z - 64) ** 2
    names = _FULL if full <= muted else _MUTED
    return b"#%02X%02X%02X %s" % (r, g, b, names[column])


def fast(items):
    labels = {}
    result = []
    for item in items:
        value = item[-17:]
        text = labels.get(value)
        if text is None:
            r, g, b = _composite(value)
            x, y, z = r, g, b
            column = 0
            if r >= 128:
                x = 255 - r
                column = 4
            if g >= 128:
                y = 255 - g
                column += 2
            if b >= 128:
                z = 255 - b
                column += 1
            # Muted squared distance minus full is 128 * (96 - x - y - z).
            names = _FULL if x + y + z <= 96 else _MUTED
            text = b"#%02X%02X%02X %s" % (r, g, b, names[column])
            labels[value] = text
        result.append(text)
    return tuple(result)
