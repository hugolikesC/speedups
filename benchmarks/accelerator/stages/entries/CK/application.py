"""Print proof labels from a still image manifest."""


def label():
    return "Print dimensions and rotation for still image proofs"


def make(seed, n, k):
    rows = []
    for i in range(n):
        preset = i % k
        # An odd stride visits distinct pairs of eight-bit crop indices.
        size = 257 * seed + 4353 * preset
        width = 640 + 16 * (size % 256)
        height = 480 + 16 * (size // 256 % 256)
        turn = 90 * ((seed + preset + preset // 256) % 4)
        rows.append(f"roll{seed:010d}-frame{i + 1:04d}.tif|{width}x{height}@{turn}")
    return tuple(rows)


def prepare(item):
    """Extract the ASCII job ticket after the file name."""
    return item.partition("|")[2].encode("ascii")


def _side(digits):
    pixels = int(digits)
    # One inch is 254 tenths of a millimetre. Round half up at 300 ppi.
    tenths = (254 * pixels + 150) // 300
    return pixels, f"{pixels} px ({tenths // 10}.{tenths % 10} mm)"


def _describe(width, height, turn):
    if turn in ("90", "270"):
        width, height = height, width
    if width[0] == height[0]:
        shape = "square"
    else:
        shape = "landscape" if width[0] > height[0] else "portrait"
    return (f"{turn} deg CW, {shape} at 300 ppi, "
            f"W {width[1]}, H {height[1]}")


def finish(value):
    """Describe the visible dimensions after clockwise rotation."""
    dimensions, _, turn = value.partition(b"@")
    width, height = dimensions.split(b"x")
    return _describe(_side(width), _side(height), turn.decode("ascii"))


def fast(items):
    labels = {}
    sides = {}
    output = []
    for item in items:
        ticket = item.partition("|")[2]
        line = labels.get(ticket)
        if line is None:
            dimensions, _, turn = ticket.partition("@")
            x, _, y = dimensions.partition("x")
            width = sides.get(x)
            if width is None:
                width = sides[x] = _side(x)
            height = sides.get(y)
            if height is None:
                height = sides[y] = _side(y)
            line = labels[ticket] = _describe(width, height, turn)
        output.append(line)
    return tuple(output)
