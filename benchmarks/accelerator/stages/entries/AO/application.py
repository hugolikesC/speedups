"""Grayscale proof for tile colors exported as XX YY RRGGBB."""


def label():
    return "Grayscale preview of RGB tile palettes"


def make(seed, n, k):
    # A strip of at most 32 rows on a 256 by 256 tile canvas.
    top = (seed - 1) % 225
    first = seed * 0x4987C5
    rows = []
    for i in range(n):
        y, x = divmod(i, 256)
        color = (first + (i % k) * 0x315D9B) & 0xFFFFFF
        rows.append(f"{x:02X} {top + y:02X} {color:06X}")
    return tuple(rows)


def prepare(item):
    return item[-6:]


def finish(value):
    red, green, blue = bytes.fromhex(value)
    return (77 * red + 150 * green + 29 * blue + 128) >> 8


def fast(items):
    if not items:
        return ()
    # Every record decodes to five bytes, including the two coordinates.
    data = bytes.fromhex("".join(items))
    # Each tile uses an independent 16-bit digit, initially the rounding bias.
    digits = bytearray(b"\x80\x00") * (len(data) // 5)
    total = int.from_bytes(digits, "little")
    for offset, weight in ((2, 77), (3, 150), (4, 29)):
        digits[::2] = data[offset::5]
        total += weight * int.from_bytes(digits, "little")
    # The largest digit is 65408, so no sum carries into its neighbor.
    return tuple(total.to_bytes(len(digits), "little")[1::2])
