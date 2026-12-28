"""Exact plate and paper coverage for interleaved one-bit CMYK proofs."""

from random import Random


_STRIP = 8192  # Multiple of the four-byte packet size.


def _counts(data):
    """Four ink counts, four coverage counts and four overprint counts."""
    c = int.from_bytes(data[0::4], "little")
    m = int.from_bytes(data[1::4], "little")
    y = int.from_bytes(data[2::4], "little")
    k = int.from_bytes(data[3::4], "little")

    # Each byte lane represents eight parallel dots. A right shift by eight
    # selects the next packet's byte when the window crosses a packet edge.
    packets, rest = divmod(len(data), 4)
    full = (1 << (8 * packets)) - 1
    shorter = full >> 8
    cm, yk = c | m, y | k
    both_cm, both_yk = c & m, y & k
    # Mask the union to complete windows. A missing lane already forces the
    # intersection to zero, so its final incomplete window needs no mask.
    return (
        c.bit_count(), m.bit_count(), y.bit_count(), k.bit_count(),
        ((cm | yk) & full).bit_count(),
        ((m | yk | (c >> 8)) & (full if rest >= 1 else shorter)).bit_count(),
        ((yk | (cm >> 8)) & (full if rest >= 2 else shorter)).bit_count(),
        ((k | ((cm | y) >> 8)) & (full if rest >= 3 else shorter)).bit_count(),
        (both_cm & both_yk).bit_count(),
        (m & both_yk & (c >> 8)).bit_count(),
        (both_yk & (both_cm >> 8)).bit_count(),
        (k & ((both_cm & y) >> 8)).bit_count(),
    )


def _answer(data, counts):
    return len(data), data[:3], data[-3:], counts[:4], counts[4:8], counts[8:]


def scan(data):
    """Summarize arbitrary bytes, including any incomplete packet at the end."""
    return _answer(data, _counts(data))


def merge(a, b):
    """Append two summaries, rotating the second into the first's alignment."""
    n, head, tail, inks, paper, over = a
    size, start, end, inks2, paper2, over2 = b
    dots = tuple(inks[j] + inks2[(j - n) % 4] for j in range(4))
    covered = [paper[j] + paper2[(j - n) % 4] for j in range(4)]
    stacked = [over[j] + over2[(j - n) % 4] for j in range(4)]
    # Both retained pieces are shorter than four. Every full window here
    # crosses the join, and every crossing window occurs here exactly once.
    seam = tail + start
    for i in range(len(seam) - 3):
        w, x, y, z = seam[i:i + 4]
        j = (n - len(tail) + i) % 4
        covered[j] += (w | x | y | z).bit_count()
        stacked[j] += (w & x & y & z).bit_count()
    return (n + size, (head + start)[:3], (tail + end)[-3:],
            dots, tuple(covered), tuple(stacked))


class _Proof:
    """Each strip owns the windows starting in it, including crossing windows."""

    __slots__ = ("size", "pieces", "totals")

    def __init__(self):
        self.size = -1
        self.pieces = []
        self.totals = [0] * 12

    def apply(self, data):
        if len(data) != self.size:
            self.size = len(data)
            self.pieces = [None] * ((self.size + _STRIP - 1) // _STRIP)
            self.totals = [0] * 12

        totals = self.totals
        for j, old in enumerate(self.pieces):
            start = j * _STRIP
            if old is not None and data.startswith(old[0], start):
                continue
            # Three bytes of lookahead suffice for any window starting here.
            piece = data[start:start + _STRIP + 3]
            current = list(_counts(piece))
            # The extra bytes belong to the next strip for individual inks.
            for index, byte in enumerate(piece[_STRIP:]):
                current[index] -= byte.bit_count()
            previous = old[1] if old is not None else (0,) * 12
            for i in range(12):
                totals[i] += current[i] - previous[i]
            self.pieces[j] = piece, current
        return _answer(data, tuple(totals))


def special():
    return _Proof()


def cases(seed):
    """A proof sheet of 24 swatches with a few tint corrections per revision."""
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    # One shuffled 8 by 8 threshold pattern per plate. A level of t marks
    # exactly t of the 64 positions in each repetition of its pattern.
    screens = [sorted(range(64), key=lambda _: draw()) for _ in range(4)]
    levels = [[pick(65), pick(65), pick(65), pick(41)] for _ in range(24)]
    stride = 512 // 8 * 4
    sheet = bytearray(stride * 360)

    def paint(index):
        top, left = divmod(index, 4)
        offset = (60 * top + 8) * stride + left * 64 + 4
        bands = []
        for row in range(8):
            packet = bytes(sum(128 >> x for x in range(8) if screen[8 * row + x] < level)
                           for screen, level in zip(screens, levels[index]))
            bands.append(packet * 14)
        for y in range(44):
            sheet[offset:offset + 56] = bands[y % 8]
            offset += stride

    for i in range(24):
        paint(i)
    # The print queue opens empty, then receives the whole sheet each time.
    proofs = [b"", bytes(sheet)]
    for _ in range(12):
        for _ in range(1 + (draw() < 0.25)):
            item, plate = pick(24), pick(4)
            old = levels[item][plate]
            delta = (1 + pick(6)) * (-1 if draw() < 0.5 else 1)
            if not 0 <= old + delta <= 64:
                delta = -delta
            levels[item][plate] = old + delta
            paint(item)
        proofs.append(bytes(sheet))
    return {"Ink coverage in revised CMYK swatch proofs": tuple(proofs)}
