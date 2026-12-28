"""Turn studio cue rows into four channel bytes per fixture."""

from operator import itemgetter


_GELS = (
    'FFFFFF', 'FFD49C', 'FF8332', 'F84458', 'D980FF', '666DFF',
    '66ABFF', '8BE1FF', '31FFD0', 'BFFF93', 'FFE66C', 'FFC1CF',
)


def label():
    return 'Studio cue export to RGBW fixture channels'


def unique(seed, n):
    """A cue sheet with four wash banks, two paired banks and two accent banks."""
    rows = []
    first = 1 + seed % 8000
    phase = seed // 8000
    for i in range(n):
        step, lamp = divmod(i, 64)
        bank, offset = divmod(lamp, 8)
        cue = first + step
        gel = _GELS[(cue // 8 + bank + phase // 510) % len(_GELS)]
        if bank < 4:
            offset = 0
        elif bank < 6:
            offset //= 2
        # A triangular fade with staggered starts for independently aimed lamps.
        tick = (phase + 7 * cue + 31 * bank + 11 * offset) % 510
        level = min(tick, 510 - tick)
        rows.append(f'C{cue:04d} F{lamp + 1:02d} {gel}{level:02X}')
    return tuple(rows)


def convert(item):
    """Apply the master level, then move the neutral component to white."""
    r, g, b, level = bytes.fromhex(item[-8:])
    r = (r * level + 127) // 255
    g = (g * level + 127) // 255
    b = (b * level + 127) // 255
    white = min(r, g, b)
    return bytes((r - white, g - white, b - white, white))


def fast(items):
    n = len(items)
    if n <= 1:
        return tuple(map(convert, items))
    if items[0] == items[-1] and items.count(items[0]) == n:
        return (convert(items[0]),) * n

    # On replay-heavy batches, avoid even slicing the same row repeatedly.
    replay = n >= 32 and len(set(items[:32])) <= 20
    rows = dict.fromkeys(items) if replay else items
    colors = {}
    packets = []
    for row in rows:
        code = row[-8:]
        packet = colors.get(code)
        if packet is None:
            packet = colors[code] = convert(row)
        packets.append(packet)
    if replay:
        rows.update(zip(rows, packets))
        return itemgetter(*items)(rows)
    return tuple(packets)
