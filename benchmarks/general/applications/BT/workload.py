"""Paper use and overflow checks for successive line-printer proofs."""

from random import Random


_HEIGHT = 60


def scan(data):
    """Return form feeds, sheets, overflowing sections, peak rows and two edges."""
    sections = data.split(b"\f")
    feeds = len(sections) - 1
    sheets = overflow = peak = 0
    for index, section in enumerate(sections):
        lines = section.count(b"\n")
        partial = bool(section) and section[-1] != 10
        height = lines + partial
        sheets += (height + _HEIGHT - 1) // _HEIGHT if height else int(index < feeds)
        overflow += height > _HEIGHT
        if height > peak:
            peak = height
        if index == 0:
            first = lines, partial
    return feeds, sheets, overflow, peak, first, (lines, partial)


def _paper(height, closed):
    return (height + _HEIGHT - 1) // _HEIGHT if height else int(closed)


def merge(a, b):
    """Join the two sections touching the cut and retain the exterior edges."""
    fa, sa, oa, pa, first, left = a
    fb, sb, ob, pb, right, last = b
    x = left[0] + left[1]
    y = right[0] + right[1]
    joined = (left[0] + right[0], right[1] if y else left[1])
    z = joined[0] + joined[1]
    # The left tail was open. The right head and the join have the same
    # terminator, which matters if either is a forced blank sheet.
    closed = fb > 0
    sheets = sa + sb - _paper(x, False) - _paper(y, closed) + _paper(z, closed)
    overflow = oa + ob - (x > _HEIGHT) - (y > _HEIGHT) + (z > _HEIGHT)
    return (fa + fb, sheets, overflow, max(pa, pb, z),
            first if fa else joined, last if fb else joined)


class _Preflight:
    def __init__(self):
        self.previous = self.result = None

    def apply(self, data):
        if data == self.previous:
            return self.result
        # Search the original buffer. No allocation of section strings.
        find, count = data.find, data.count
        start = feeds = sheets = overflow = peak = 0
        while True:
            end = find(12, start)
            closed = end >= 0
            if not closed:
                end = len(data)
            breaks = count(10, start, end)
            partial = start < end and data[end - 1] != 10
            height = breaks + partial
            if not feeds:
                first = breaks, partial
            if height:
                sheets += 1 + (height - 1) // _HEIGHT
                if height > peak:
                    peak = height
                if height > _HEIGHT:
                    overflow += 1
            elif closed:
                sheets += 1
            if not closed:
                break
            feeds += 1
            start = end + 1
        self.previous = data
        self.result = feeds, sheets, overflow, peak, first, (breaks, partial)
        return self.result


def special():
    return _Preflight()


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    shades = ("Ivory", "White", "Blue", "Sage", "Sand", "Pearl")
    formats = ("A3", "A4", "A5", "B5", "Letter", "DL")
    weights = (80, 90, 100, 120, 160, 200, 250, 300)
    packs = (25, 50, 100, 250, 500)

    def section(edition, family, eol):
        lines = [f"Paper catalogue {edition:04d}   Range {family:02d}",
                 "Stock code    Shade    Format   gsm Pack"]
        for item in range(1, 43 + pick(31)):
            shade = shades[pick(len(shades))]
            size = formats[pick(len(formats))]
            gsm = weights[pick(len(weights))]
            pack = packs[pick(len(packs))]
            lines.append(f"{edition:04d}-{family:02d}-{item:03d}   {shade:<8} {size:<7} {gsm:3d} {pack:4d}")
        return eol.join(lines).encode("ascii")

    proofs = [b""]  # The press queue starts empty.
    for job in range(5):
        edition = 1000 * (job + 1) + pick(1000)
        eol = ("\n", "\r\n")[pick(2)]
        size = 10 + pick(6)
        families = list(range(1, size + 1))
        sections = [section(edition, f, eol) for f in families]
        ending = (b"", b"\f", eol.encode("ascii"))[pick(3)]
        for draft in range(4):
            if draft:
                replace = (size + 1) // 2 + pick(size // 4 + 1)
                for i in sorted(range(size), key=lambda _: draw())[:replace]:
                    sections[i] = section(edition, families[i], eol)
                if draft == 2:
                    i = pick(size - 1)
                    for sequence in (families, sections):
                        sequence[i], sequence[i + 1] = sequence[i + 1], sequence[i]
            proofs.append(b"\f".join(sections) + ending)
    return {"Paper catalogue proof pagination": tuple(proofs)}
