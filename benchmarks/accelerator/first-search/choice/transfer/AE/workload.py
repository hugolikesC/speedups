"""Synthetic binary captures from machine controllers polling motor axes.

Each file starts with an eight-byte capture header. Every eight-byte reading
starts with FF 00, a controller address, an axis and a channel. A rolling
scan counter and a 14-bit measurement follow. Only frame starts contain FF.

The search list mixes controller, axis and channel markers. Eight controllers
are online, with different axes running each shift. Four offline controllers
remain in the equipment register, so their markers always miss.
"""

from random import Random


# Speed is sampled on alternate scans, load twice per cycle and the
# remaining diagnostic channels once each. Axes have staggered phases.
_POLL = (0, 1, 0, 2, 0, 3, 0, 4, 0, 1, 0, 5, 0, 6, 0, 7)
_AXES = range(0x20, 0x30)


def _markers(rng, addresses, total):
    controllers = [bytes((0xff, 0, addr)) for addr in addresses]
    words = rng.sample(controllers, 2)
    axes = [tag + bytes((axis,)) for tag in controllers for axis in _AXES]
    # Each axis has eight channel markers and one shorter axis marker.
    for code in rng.sample(range(9 * len(axes)), total - 2):
        index, channel = divmod(code, 9)
        tag = axes[index]
        words.append(tag if channel == 8 else tag + bytes((channel,)))
    return words


def generate(seed, count, length, terms):
    rng = Random(seed)
    addresses = rng.sample(range(0x80, 0xf0), 12)
    online, offline = addresses[:8], addresses[8:]
    serial = rng.randrange(1 << 14)
    files = []
    for i in range(count):
        address = online[i % len(online)]
        axes = rng.sample(_AXES, rng.randint(8, 16))
        phase = rng.randrange(16)
        number = (serial + i) % (1 << 14)
        buf = bytearray((0xfe, 0, 1, address, number >> 7, number & 127,
                         len(axes), phase))
        levels = [rng.randrange(512, 15872) for _ in range(8)]
        for j in range((length - 1) // 8):
            scan, slot = divmod(j, len(axes))
            axis = axes[slot]
            channel = _POLL[(phase + scan + axis) % 16]
            value = levels[channel] + rng.getrandbits(6) - 32
            buf.extend((0xff, 0, address, axis, channel, scan & 127,
                        value >> 7, value & 127))
        del buf[length:]
        files.append(bytes(buf))

    reserve = terms // 4
    words = _markers(rng, online, terms - reserve)
    words.extend(_markers(rng, offline, reserve))
    rng.shuffle(words)
    return tuple(files), tuple(words)
