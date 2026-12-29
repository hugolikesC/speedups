"""Export drawing fills as CSS swatches and linear RGB for compositing."""


def label():
    return "Drawing palette to packed linear RGB"


def make(seed, n, k):
    """Each record holds a distinct drawing slot above a 24-bit sRGB fill."""
    if not n:
        return ()
    first_slot = ((seed - 1) >> 24) * 8192
    origin = (seed * 0x3168A5) & 0xFFFFFF
    return tuple(
        ((first_slot + i) << 24) | ((origin + (i % k) * 0x573DA7) & 0xFFFFFF)
        for i in range(n)
    )


def prepare(item):
    return f"#{item & 0xFFFFFF:06x}"


def _linear16(code):
    x = code / 255
    linear = x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4
    return round(linear * 65535)


def finish(value):
    red, green, blue = bytes.fromhex(value[1:])
    return (_linear16(red) << 32) | (_linear16(green) << 16) | _linear16(blue)


def fast(items):
    if not items:
        return ()
    # Codes are interchangeable across channels. Zero is a valid intensity.
    levels = [-1] * 256
    colors = {}
    result = []
    for item in items:
        rgb = item & 0xFFFFFF
        packed = colors.get(rgb, -1)
        if packed < 0:
            red, green, blue = rgb >> 16, (rgb >> 8) & 255, rgb & 255
            if levels[red] < 0:
                levels[red] = _linear16(red)
            if levels[green] < 0:
                levels[green] = _linear16(green)
            if levels[blue] < 0:
                levels[blue] = _linear16(blue)
            packed = (levels[red] << 32) | (levels[green] << 16) | levels[blue]
            colors[rgb] = packed
        result.append(packed)
    return tuple(result)
