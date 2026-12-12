"""Two small graphics pipelines with one lookup or blend per requested pixel."""
from hashlib import sha256
from itertools import product
from types import MappingProxyType


# Two-character palette codes for a six-level RGB cube, blue changing fastest.
_PALETTE = MappingProxyType({
    f"{index:02x}": bytes(rgb)
    for index, rgb in enumerate(product(range(0, 256, 51), repeat=3))
})


def lookup(code):
    """Read one pixel of indexed artwork as three RGB bytes."""
    return _PALETTE[code]


def _weaves(seed):
    rows = []
    for design in range(3):
        params = sha256(f"twill/{seed}/{design}".encode("ascii")).digest()
        # Mirror five colored bands, then repeat this pattern along both axes.
        threads = []
        for color, width in zip(params[:5], params[5:10]):
            threads.extend([color % 216] * (1 + width % 4))
        repeat = threads + threads[::-1]
        for y in range(24):
            row = []
            for x in range(24):
                # In a 2/2 twill the visible thread switches every two crossings.
                strand = x if (x - y) % 4 < 2 else y
                row.append(f"{repeat[strand % len(repeat)]:02x}")
            rows.append(row)
    return rows


def blend(key):
    """Flatten an opaque RGB base and straight RGBA samples, bottom to top."""
    data = bytes.fromhex(key)
    if len(data) == 3:
        return data
    r, g, b = data[:3]
    for i in range(3, len(data), 4):
        red, green, blue, alpha = data[i:i + 4]
        back = 255 - alpha
        r = (red * alpha + r * back + 127) // 255
        g = (green * alpha + g * back + 127) // 255
        b = (blue * alpha + b * back + 127) // 255
    return bytes((r, g, b))


def _painting(seed):
    # Place eight soft brush dabs near the centers of a four-by-two grid.
    layers = []
    for i in range(8):
        params = sha256(f"paint/{seed}/{i}".encode("ascii")).digest()
        cx = 5 + 10 * (i % 4) + (params[0] % 7 - 3)
        cy = 7 + 15 * (i // 4) + (params[1] % 9 - 4)
        radius = 7 + params[2] % 7
        layers.append((cx, cy, radius * radius, params[3:6]))

    rows = []
    for y in range(30):
        row = []
        for x in range(40):
            tint = x * 255 // 39
            samples = bytearray((tint, 153, 255 - tint))
            for cx, cy, radius2, rgb in layers:
                distance2 = (x - cx) ** 2 + (y - cy) ** 2
                if distance2 < radius2:
                    samples.extend(rgb)
                    samples.append(255 * (radius2 - distance2) // radius2)
            row.append(samples.hex())
        rows.append(row)
    return rows


def cases(seed):
    """Yield the swatch scanlines followed by the painting scanlines."""
    yield "i-twill", lookup, _weaves(seed)
    yield "i-dabs", blend, _painting(seed)
