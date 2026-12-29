"""Count image tiles touched by each section of a large drawing."""

from binascii import unhexlify


def label():
    return "Image tile counts for drawing sections"


def make(seed, n, k):
    boxes = []
    for j in range(k):
        # Put each distinct upper left corner in its own grid cell.
        row, col = divmod(j, 128)
        x0 = col * 512 + (seed * 177 + j * 37) % 512
        y0 = row * 1024 + (seed * 683 + j * 53) % 1024
        x1 = min(65535, x0 + 63 + (seed * 269 + j * 121) % 2048)
        y1 = min(65535, y0 + 63 + (seed * 113 + j * 139) % 2048)
        boxes.append(b"%04X%04X%04X%04X" % (x0, y0, x1, y1))

    first = (seed << 16) + 1
    return tuple(b"%016X" % (first + i) + boxes[i % k] for i in range(n))


def prepare(item):
    return item[16:]


def finish(value):
    # The high byte of each big-endian pixel coordinate is its tile index.
    coords = unhexlify(value)
    columns = coords[4] - coords[0] + 1
    rows = coords[6] - coords[2] + 1
    return columns * rows


def _tile_gaps(data, offset):
    # One base-256 digit per section. The end is at least the start in
    # every digit, so subtraction cannot borrow from another section.
    starts = int.from_bytes(data[offset::16], "little")
    ends = int.from_bytes(data[offset + 4::16], "little")
    return (ends - starts).to_bytes(len(data) // 16, "little")


def fast(items):
    if not items:
        return ()
    data = unhexlify(b"".join(items))
    # Every decoded record has an eight-byte ID and four two-byte bounds.
    dx = _tile_gaps(data, 8)
    dy = _tile_gaps(data, 10)
    # Add one only after unpacking. A full span can be 256 tiles wide.
    count = len(dx)
    if dx.count(dx[0]) == count and dy.count(dy[0]) == count:
        return ((dx[0] + 1) * (dy[0] + 1),) * count
    return tuple((w + 1) * (h + 1) for w, h in zip(dx, dy))
