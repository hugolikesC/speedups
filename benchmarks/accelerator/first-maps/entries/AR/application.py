"""Convert a four-fader lighting cue to a packed linear dimmer word."""

from struct import Struct


def label():
    return "Studio lighting cue to four linear dimmer levels"


def unique(seed, n):
    # An odd step traverses all 32-bit words before repeating.
    start = seed * 0x254F7DB5
    return tuple(f"{(start + i * 0x43916FC7) & 0xFFFFFFFF:08X}" for i in range(n))


def convert(item):
    word = 0
    for code in bytes.fromhex(item):
        # Invert CIE lightness L* = 100 * code / 255 with integer ratios.
        if 100 * code <= 8 * 255:
            numerator = 100 * code * 27
            denominator = 24389
        else:
            numerator = 255 * (100 * code + 16 * 255) ** 3
            denominator = (116 * 255) ** 3
        drive = (numerator + denominator // 2) // denominator
        word = (word << 8) | drive
    return word


def fast(items):
    n = len(items)
    if n < 2:
        return tuple(map(convert, items))
    if items[0] == items[-1] and items.count(items[0]) == n:
        return (convert(items[0]),) * n

    # A table costs 256 channel conversions. Look for a smaller problem
    # when the first 64 cues have many repetitions.
    if n < 64 or len(set(items[:64])) <= 16:
        cues = dict.fromkeys(items)
        if len(cues) < 64:
            if len(cues) == n:
                return tuple(map(convert, items))
            for cue in cues:
                cues[cue] = convert(cue)
            return tuple(map(cues.__getitem__, items))

    # The cubic ratio reduces by 20 before cubing. Codes 0..20 use
    # the linear branch. Every input occupies exactly four bytes.
    table = bytes(
        (2700 * c + 24389 // 2) // 24389 if c <= 20 else
        (255 * (5 * c + 204) ** 3 + 1479 ** 3 // 2) // (1479 ** 3)
        for c in range(256)
    )
    levels = bytes.fromhex("".join(items)).translate(table)
    return Struct(f">{n}I").unpack(levels)
