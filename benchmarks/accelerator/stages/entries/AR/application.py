"""Convert pixel edits to indices in an editor's six-level RGB palette."""

from binascii import unhexlify


def label():
    return "Map pixel edits to a 216-color drawing palette"


def make(seed, n, k):
    if not n:
        return ()
    first_address = (seed - 1) // 65536
    first_color = (seed * 0xB5ED7) & 0xFFFFFF
    # An odd stride visits every 24-bit color before repeating.
    return tuple(
        f"{first_address + i:04X} {(first_color + (i % k) * 0x479B61) & 0xFFFFFF:06X}"
        for i in range(n)
    )


def prepare(item):
    """Extract the printable RGB key from one AAAA RRGGBB edit."""
    return item[5:].encode("ascii")


def finish(value):
    """Find the nearest palette point in RGB coordinates."""
    r, g, b = unhexlify(value)
    return 36 * ((r + 25) // 51) + 6 * ((g + 25) // 51) + (b + 25) // 51


def fast(items):
    if not items:
        return ()
    # Six runs of width 51, with 25 unused steps trimmed off both ends.
    ramp = b"".join(bytes((level,)) * 51 for level in range(6))[25:-25]
    # Decoding yields two address bytes and three color bytes per edit.
    levels = bytes.fromhex(" ".join(items)).translate(ramp)
    red = levels[2::5]
    r = int.from_bytes(red, "big")
    g = int.from_bytes(levels[3::5], "big")
    b = int.from_bytes(levels[4::5], "big")
    # Each index is at most 215, so adjacent bytes cannot affect each other.
    packed = 36 * r + 6 * g + b
    return tuple(packed.to_bytes(len(red), "big"))
