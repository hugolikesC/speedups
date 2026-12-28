"""Plan the number of raster preview levels for each design layer."""


def label():
    return "Design editor raster preview level counts"


def unique(seed, n):
    """Walk distinct longer-edge lengths with an odd stride modulo 65536."""
    group, start = divmod(seed, 65536)
    stride = 2 * (start + group) + 1
    return tuple((start + stride * i) % 65536 for i in range(n))


def convert(item):
    """Count the original and each halved preview down to one pixel."""
    return item.bit_length()


def fast(items):
    """Apply the integer operation directly to all longer-edge lengths."""
    return tuple(map(int.bit_length, items))
