"""Turn four-zone lighting cues into twelve channels for a GRB light bar."""

from binascii import hexlify, unhexlify
from operator import itemgetter
from struct import Struct


def label():
    return "Four-zone studio light bar cue conversion"


def unique(seed, n):
    cues = []
    for i in range(n):
        # An odd stride permutes six-byte pairs of endpoint colours.
        index = (seed - 1) * 8192 + i
        pair = (0xDE55121747CD + 0x2345591B4F2D * index) & 0xFFFFFFFFFFFF
        ends = pair.to_bytes(6, "big")
        left, right = ends[:3], ends[3:]
        near = bytes((2 * a + b + 1) // 3 for a, b in zip(left, right))
        far = bytes((a + 2 * b + 1) // 3 for a, b in zip(left, right))
        cues.append(hexlify(left + near + far + right))
    return tuple(cues)


def convert(item):
    """Apply the desk's square dimmer curve and emit green, red, blue per zone."""
    rgb = unhexlify(item)
    packet = bytearray(12)
    for i in range(0, 12, 3):
        red, green, blue = rgb[i], rgb[i + 1], rgb[i + 2]
        packet[i] = (green * green + 127) // 255
        packet[i + 1] = (red * red + 127) // 255
        packet[i + 2] = (blue * blue + 127) // 255
    return bytes(packet)


def fast(items):
    n = len(items)
    if n < 2:
        return tuple(map(convert, items))

    distinct = dict.fromkeys(items)
    count = len(distinct)
    if count == 1:
        return (convert(items[0]),) * n

    # Save scalar work on short runs. For bulk work require more repetition.
    compact = count < n if 12 * n < 256 else 2 * count <= n
    batch = tuple(distinct) if compact else items
    if 12 * len(batch) < 256:
        packets = map(convert, batch)
    else:
        curve = bytes([(level * level + 127) // 255 for level in range(256)])
        rgb = unhexlify(b"".join(batch)).translate(curve)
        wire = bytearray(rgb)
        wire[0::3] = rgb[1::3]
        wire[1::3] = rgb[0::3]
        packets = map(itemgetter(0), Struct("12s").iter_unpack(wire))

    if compact:
        return itemgetter(*items)(dict(zip(batch, packets)))
    return tuple(packets)
