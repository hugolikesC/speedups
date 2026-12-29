"""Show linear-light RGB values next to the sRGB paints in a vector drawing."""


def label():
    return "Linear RGB readouts for vector fill and stroke colors"


def make(seed, n, k):
    roles = (b"fill", b"stroke")
    base = seed * 0xB7311
    return tuple(
        b"Board%d Object%04d %b #%06X" % (
            seed, i // 2 + 1, roles[i % 2], (base + (i % k) * 0x4D89AD) & 0xFFFFFF
        )
        for i in range(n)
    )


def prepare(item):
    return int(item[-6:], 16)


def _linear(channel):
    u = channel / 255
    if u <= 0.04045:
        return u / 12.92
    return ((u + 0.055) / 1.055) ** 2.4


def finish(value):
    r, g, b = value >> 16, (value >> 8) & 255, value & 255
    return b"#%06X  R %d -> %.5f  G %d -> %.5f  B %d -> %.5f" % (
        value, r, _linear(r), g, _linear(g), b, _linear(b)
    )


def fast(items):
    if not items:
        return ()
    channels = [None] * 256
    colors = {}
    output = []

    def render(c):
        part = b"%d -> %.5f" % (c, _linear(c))
        channels[c] = part
        return part

    for item in items:
        # The six digits determine the whole row, even across different boards.
        digits = item[-6:]
        row = colors.get(digits)
        if row is None:
            value = int(digits, 16)
            r, g, b = value >> 16, (value >> 8) & 255, value & 255
            row = b"".join((
                b"#", digits.upper(),
                b"  R ", channels[r] or render(r),
                b"  G ", channels[g] or render(g),
                b"  B ", channels[b] or render(b),
            ))
            colors[digits] = row
        output.append(row)
    return tuple(output)
