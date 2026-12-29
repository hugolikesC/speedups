"""Prepare still-image layout attributes for an ASCII gallery export."""

_PROFILE_START = 16


def label():
    return "Gallery image dimensions after rotation"


def make(seed, n, k):
    # Four quarter-turn codes and two independent 512-step size axes.
    start = 104729 * seed + (seed >> 20)
    rows = []
    for i in range(n):
        code = (start + 400009 * (i % k)) % (1 << 20)
        width = 256 + 8 * ((code // 4) % 512)
        height = 256 + 8 * (code // 2048)
        rows.append(b"%010d/%04d|%dx%d@%d" %
                    (seed, i + 1, width, height, code % 4))
    return tuple(rows)


def prepare(item):
    # The collection and image numbers occupy 16 bytes including delimiters.
    return item[_PROFILE_START:].decode("ascii")


def finish(value):
    width, height = map(int, value[:-2].split("x"))
    if value[-1] in "13":
        width, height = height, width
    if width == height:
        shape = "square"
    else:
        shape = "landscape" if width > height else "portrait"
    return f'width="{width}" height="{height}" class="{shape}"'.encode("ascii")


def fast(items):
    # A half turn leaves both the display size and layout class unchanged.
    layouts = ({}, {})
    result = []
    for item in items:
        swap = item[-1] & 1
        cache = layouts[swap]
        size = item[_PROFILE_START:-2]
        attrs = cache.get(size)
        if attrs is None:
            width, height = size.split(b"x")
            if swap:
                width, height = height, width
            # Canonical positive decimals compare by length, then by digits.
            if width == height:
                shape = b"square"
            else:
                w, h = len(width), len(height)
                wider = width > height if w == h else w > h
                shape = b"landscape" if wider else b"portrait"
            attrs = b'width="%b" height="%b" class="%b"' % (width, height, shape)
            cache[size] = attrs
        result.append(attrs)
    return tuple(result)
